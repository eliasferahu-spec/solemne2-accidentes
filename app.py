"""App Streamlit: accidentes del trabajo y de trayecto por región (SUSESO, datos.gob.cl).

Ejecutar con:  streamlit run app.py
"""
from datetime import datetime

import matplotlib.pyplot as plt
import streamlit as st

import charts
import config
import data_loader
import processing as pr

st.set_page_config(page_title="Accidentes laborales por región", layout="wide")


def fmt(n):
    return f"{n:,.0f}".replace(",", ".")


def pct(x):
    return f"{x:.1f}%".replace(".", ",")


def mostrar(fig):
    st.pyplot(fig, width="stretch")
    plt.close(fig)  # sin esto matplotlib acumula figuras en memoria en cada rerun


# ---------------- Barra lateral ----------------
st.sidebar.header("Filtros")

nombres = {r: r.removeprefix("Del ").removeprefix("De ") for r in config.REGIONES}
region = st.sidebar.selectbox(
    "Región", config.REGIONES, index=config.REGIONES.index(config.REGION_RESPALDO),
    format_func=nombres.get,
)
anio_desde, anio_hasta = st.sidebar.slider(
    "Años", config.ANIO_MIN, config.ANIO_MAX, (config.ANIO_REGISTROS, config.ANIO_MAX)
)
if anio_desde < config.ANIO_REGISTROS:
    st.sidebar.caption(
        "Antes de 2021 la SUSESO publicaba boletines agregados: la mayoría de los "
        "campos vienen como «Sin información» y los totales no son del todo comparables."
    )

with st.sidebar.expander("Opciones de revisión"):
    forzar_respaldo = st.checkbox(
        "Usar respaldo local", help="Sirve para presentar sin internet o si el portal está caído."
    )
    if st.button("Volver a consultar la API"):
        data_loader._api_cacheada.clear()

try:
    crudo, fuente, aviso = data_loader.cargar_datos(
        region, range(anio_desde, anio_hasta + 1), forzar_respaldo
    )
except data_loader.ConsultaMuyGrande as e:
    st.error(
        f"La consulta trae {fmt(e.args[0])} registros y supera el tope de {fmt(config.MAX_FILAS)}. "
        "Reduce el rango de años en la barra lateral (en la Región Metropolitana, uno o dos años)."
    )
    st.stop()
df, reporte = pr.limpiar(crudo)

if df.empty:
    st.warning("No hay registros para esa combinación de región y años.")
    st.stop()

origenes = st.sidebar.multiselect("Origen", ["Trabajo", "Trayecto"], default=["Trabajo", "Trayecto"])
tamanos = st.sidebar.multiselect(
    "Tamaño de empresa", [t for t in pr.ORDEN_TAMANO if t in set(df["tamano_empresa"].astype(str))],
    placeholder="Todos",
)
actividades = st.sidebar.multiselect(
    "Actividad económica", sorted(df["actividad"].unique()), placeholder="Todas"
)
dff = pr.aplicar_filtros(df, origenes, tamanos, actividades)

# ---------------- Encabezado ----------------
region_txt = df["region"].iloc[0]
st.title(f"Accidentes laborales con incapacidad · {region_txt}")
st.caption(
    f"Accidentes calificados como de origen laboral que generaron días de reposo. "
    f"Fuente: Superintendencia de Seguridad Social (SUSESO), [datos.gob.cl]({config.DATASET_URL}). "
    f"Origen de los datos en esta sesión: **{'API en línea' if fuente == 'api' else 'respaldo local'}** · "
    f"consultado {datetime.now():%d-%m-%Y %H:%M}."
)
if aviso:
    st.warning(aviso)
if dff.empty:
    st.info("Los filtros dejaron la tabla vacía. Prueba quitando alguno en la barra lateral.")
    st.stop()

k = pr.kpis(dff)
completos = pr.anios_completos(dff)

tab_res, tab_evo, tab_como, tab_quien, tab_datos = st.tabs(
    ["Resumen", "Evolución", "Cómo ocurren", "Quiénes se accidentan", "Datos y calidad"]
)

# ---------------- Resumen ----------------
with tab_res:
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Accidentes en el período", fmt(k["total"]))
    c2.metric("Del trabajo", fmt(k["trabajo"]))
    c3.metric("De trayecto", fmt(k["trayecto"]),
              help=f"{pct(k['pct_trayecto'])} del total del período.")
    c3.caption(f"{pct(k['pct_trayecto'])} del total")
    c4.metric("Mujeres", pct(k["pct_mujeres"]),
              help="Porcentaje sobre los accidentes con sexo informado.")
    if k["variacion"] is not None:
        a0, a1 = k["anio_ref"]
        # delta_color inverse: que suban los accidentes es malo, así que va en rojo
        c5.metric(f"Accidentes {a1}", fmt(k["total_ult"]),
                  delta=f"{k['variacion']:+.1f}% vs {a0}".replace(".", ","),
                  delta_color="inverse", help="Compara solo años con los 12 meses cargados.")
    else:
        c5.metric("Último año completo", "s/d", help="Se necesitan al menos dos años completos.")

    mostrar(charts.barras_anuales(
        pr.resumen_anual(dff), completos, f"Accidentes por año y origen · {region_txt}"
    ))
    if k["mes_peak"]:
        mes, n = k["mes_peak"]
        st.markdown(f"El mes con más accidentes del período fue **{mes:%m-%Y}**, con {fmt(n)} casos.")
    incompletos = sorted(set(dff["anio"]) - set(completos))
    if incompletos:
        st.caption(f"Años con meses faltantes (barra con trama): {', '.join(map(str, incompletos))}. "
                   "No se comparan contra años completos.")

# ---------------- Evolución ----------------
with tab_evo:
    mostrar(charts.linea_mensual(pr.serie_mensual(dff), "Accidentes por mes según origen"))
    st.markdown(
        "La línea mensual sirve para ver estacionalidad y cambios de nivel. "
        "Una caída en los últimos meses puede ser rezago de calificación y no una mejora real."
    )
    mostrar(charts.linea_pct_mujeres(
        pr.participacion_mujeres_anual(dff), "Participación de mujeres en los accidentes, por año"
    ))

# ---------------- Cómo ocurren ----------------
with tab_como:
    vista = st.radio(
        "Variable", ["Forma del accidente", "Agente", "Parte del cuerpo", "Actividad económica"],
        horizontal=True,
    )
    top_n = st.slider("Categorías a mostrar", 5, 15, 8)
    columna = {"Forma del accidente": "forma", "Agente": "agente",
               "Parte del cuerpo": "parte_cuerpo", "Actividad económica": "actividad"}[vista]

    base = dff
    if columna in ("forma", "agente"):
        base = pr.solo_con_detalle(dff)
        st.caption(f"Forma y agente solo vienen informados desde {config.ANIO_DETALLE}; "
                   "por eso este gráfico usa únicamente esos años.")
    if base.empty:
        st.info(f"Con el rango de años elegido no hay datos de {vista.lower()}.")
    else:
        rank = pr.ranking(base, columna, n=top_n)
        anios_txt = f"{base['anio'].min()}–{base['anio'].max()}"
        mostrar(charts.barras_ranking(rank, f"{vista}: principales categorías ({anios_txt})"))
        st.caption("Porcentajes calculados sobre los accidentes con la variable informada.")

# ---------------- Quiénes ----------------
with tab_quien:
    mostrar(charts.barras_edad_sexo(pr.edad_por_sexo(dff), "Accidentes por tramo de edad y sexo"))
    por_tamano = (dff.groupby("tamano_empresa", observed=True)["total"].sum()
                     .drop(pr.SIN_INFO, errors="ignore"))
    mostrar(charts.barras_tamano(por_tamano, "Accidentes según tamaño de la empresa"))
    st.caption("Las empresas grandes concentran más accidentes en parte porque concentran más "
               "trabajadores. Sin el número de trabajadores protegidos no se puede hablar de tasa.")
    nac = pr.ranking(dff, "nacionalidad", excluir_sin_info=True)
    if "Extranjera" in nac.index:
        st.metric("Accidentes de trabajadores extranjeros", pct(nac.loc["Extranjera", "pct"]))

# ---------------- Datos y calidad ----------------
with tab_datos:
    col_a, col_b = st.columns([1, 2])
    with col_a:
        st.subheader("Limpieza aplicada")
        st.table({
            "Paso": ["Filas recibidas", "Fecha o total inválido (descartadas)",
                     "Total igual a 0 (descartadas)", "Duplicados eliminados",
                     "Total ≠ mujer + hombre + s/i (revisadas, se conservan)", "Filas finales"],
            "Filas": [fmt(reporte["filas_recibidas"]), fmt(reporte["filas_fecha_o_total_invalido"]),
                      fmt(reporte["filas_total_cero"]), fmt(reporte["duplicados_eliminados"]),
                      fmt(reporte["filas_total_no_cuadra"]), fmt(reporte["filas_finales"])],
        })
    with col_b:
        st.subheader("% de accidentes «Sin información» por variable y año")
        st.dataframe(pr.calidad(df).style.format(lambda v: pct(v)).background_gradient(
            cmap="Oranges", vmin=0, vmax=100), width="stretch")

    st.subheader("Registros filtrados")
    vista_df = dff.drop(columns=["origen_corto"]).sort_values("periodo")
    vista_df["periodo"] = vista_df["periodo"].dt.strftime("%Y-%m")
    st.dataframe(vista_df, width="stretch", hide_index=True, height=320)
    st.download_button("Descargar CSV filtrado", vista_df.to_csv(index=False).encode("utf-8-sig"),
                       file_name=f"accidentes_{region_txt.lower().replace(' ', '_')}.csv",
                       mime="text/csv")
    with st.expander("Endpoint consultado"):
        st.code(f"GET {config.API_URL}?resource_id={config.RESOURCE_ID}"
                f'&filters={{"Region": "{region}", "Ano": [{anio_desde}..{anio_hasta}]}}'
                f"&limit={config.PAGE_SIZE}&offset=0", language="text")
