"""Limpieza y cálculos. No importa streamlit, así se puede probar con pytest sin levantar la app."""
import pandas as pd

import config

RENOMBRAR = {
    "Region": "region",
    "Periodo": "periodo",
    "Origen": "origen",
    "Tamano de empresa": "tamano_empresa",
    "Ano": "anio",
    "Agente del accidente": "agente",
    "Forma del accidente": "forma",
    "Nacionalidad": "nacionalidad",
    "Actividad economica (CIIU 2012)": "actividad",
    "Parte del cuerpo": "parte_cuerpo",
    "Organismo administrador": "organismo",
    "Tramo de edad": "tramo_edad",
    "Mujer": "mujer",
    "Hombre": "hombre",
    "Sin informacion": "sexo_sin_info",
    "Total": "total",
}

SIN_INFO = "Sin información"
ORDEN_TAMANO = ["1-9", "10-25", "26-49", "50-99", "100-199", "200-499",
                "500-999", "1000 y más", "Independiente", SIN_INFO]
ORDEN_EDAD = ["24 o menos", "Entre 25 y 34", "Entre 35 y 44", "Entre 45 y 54",
              "Entre 55 y 64", "Mayor de 65", SIN_INFO]
TEXTO_COLS = ["region", "origen", "tamano_empresa", "agente", "forma", "nacionalidad",
              "actividad", "parte_cuerpo", "organismo", "tramo_edad"]


def limpiar(df_crudo):
    """Devuelve (df_limpio, reporte) con lo que se corrigió, para mostrarlo en la app."""
    reporte = {"filas_recibidas": len(df_crudo)}
    df = df_crudo.drop(columns=["_id"], errors="ignore").rename(columns=RENOMBRAR)

    for col in TEXTO_COLS:
        df[col] = df[col].astype("string").str.strip()

    # La fuente trae el tamaño de empresa entre comillas dobles: '"1-9"'.
    df["tamano_empresa"] = df["tamano_empresa"].str.strip('"')

    # Conviven "Sin Información" y "Sin información" según la columna.
    for col in TEXTO_COLS:
        df[col] = df[col].replace({"Sin Información": SIN_INFO, "": SIN_INFO}).fillna(SIN_INFO)

    # "De Antofagasta" -> "Antofagasta"; se ve mejor en títulos y filtros.
    df["region"] = df["region"].str.replace(r"^Del? ", "", regex=True)

    # "Sin informacion" viene como texto aunque es un conteo.
    for col in ["mujer", "hombre", "sexo_sin_info", "total", "anio"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df["periodo"] = pd.to_datetime(df["periodo"], format="%Y-%m", errors="coerce")
    malas = df["periodo"].isna() | df["total"].isna()
    reporte["filas_fecha_o_total_invalido"] = int(malas.sum())
    df = df[~malas]

    # Total manda; si no cuadra con la suma por sexo se deja registro pero no se descarta.
    suma_sexo = df[["mujer", "hombre", "sexo_sin_info"]].fillna(0).sum(axis=1)
    reporte["filas_total_no_cuadra"] = int((suma_sexo != df["total"]).sum())

    reporte["filas_total_cero"] = int((df["total"] <= 0).sum())
    df = df[df["total"] > 0]

    antes = len(df)
    df = df.drop_duplicates()
    reporte["duplicados_eliminados"] = antes - len(df)

    df["anio"] = df["anio"].astype(int)
    for col in ["mujer", "hombre", "sexo_sin_info", "total"]:
        df[col] = df[col].fillna(0).astype(int)
    df["tamano_empresa"] = pd.Categorical(df["tamano_empresa"], categories=ORDEN_TAMANO, ordered=True)
    df["tramo_edad"] = pd.Categorical(df["tramo_edad"], categories=ORDEN_EDAD, ordered=True)
    df["origen_corto"] = df["origen"].map({
        "Accidentes del trabajo": "Trabajo",
        "Accidentes de trayecto": "Trayecto",
    }).fillna(df["origen"])

    reporte["filas_finales"] = len(df)
    return df.reset_index(drop=True), reporte


def aplicar_filtros(df, origenes=None, tamanos=None, actividades=None):
    m = pd.Series(True, index=df.index)
    if origenes:
        m &= df["origen_corto"].isin(origenes)
    if tamanos:
        m &= df["tamano_empresa"].isin(tamanos)
    if actividades:
        m &= df["actividad"].isin(actividades)
    return df[m]


def anios_completos(df):
    """Años con los 12 meses cargados. El último año del portal casi siempre viene a medias."""
    meses = df.groupby("anio")["periodo"].nunique()
    return sorted(meses[meses == 12].index.tolist())


def kpis(df):
    total = int(df["total"].sum())
    por_origen = df.groupby("origen_corto")["total"].sum()
    sexo_conocido = df["mujer"].sum() + df["hombre"].sum()
    res = {
        "total": total,
        "trabajo": int(por_origen.get("Trabajo", 0)),
        "trayecto": int(por_origen.get("Trayecto", 0)),
        "pct_trayecto": por_origen.get("Trayecto", 0) / total * 100 if total else 0,
        "pct_mujeres": df["mujer"].sum() / sexo_conocido * 100 if sexo_conocido else 0,
        "variacion": None,
        "anio_ref": None,
        "total_ult": None,
        "mes_peak": None,
    }
    completos = anios_completos(df)
    if len(completos) >= 2:
        ult, prev = completos[-1], completos[-2]
        t_ult = df.loc[df["anio"] == ult, "total"].sum()
        t_prev = df.loc[df["anio"] == prev, "total"].sum()
        if t_prev:
            res["variacion"] = (t_ult - t_prev) / t_prev * 100
            res["anio_ref"] = (prev, ult)
            res["total_ult"] = int(t_ult)
    if total:
        mensual = df.groupby("periodo")["total"].sum()
        res["mes_peak"] = (mensual.idxmax(), int(mensual.max()))
    return res


def serie_mensual(df):
    return (df.pivot_table(index="periodo", columns="origen_corto", values="total",
                           aggfunc="sum", fill_value=0)
              .sort_index())


def resumen_anual(df):
    tabla = df.pivot_table(index="anio", columns="origen_corto", values="total",
                           aggfunc="sum", fill_value=0)
    tabla["Total"] = tabla.sum(axis=1)
    tabla["Meses con datos"] = df.groupby("anio")["periodo"].nunique()
    return tabla


def ranking(df, col, n=10, excluir_sin_info=True):
    """Top n categorías con su participación. Sin información se saca del denominador
    para no subestimar las categorías que sí están informadas."""
    s = df.groupby(col, observed=True)["total"].sum()
    if excluir_sin_info:
        s = s.drop(SIN_INFO, errors="ignore")
    s = s.sort_values(ascending=False)
    pct = s / s.sum() * 100 if s.sum() else s
    return pd.DataFrame({"accidentes": s, "pct": pct}).head(n)


def edad_por_sexo(df):
    d = df[df["tramo_edad"] != SIN_INFO]
    return (d.groupby("tramo_edad", observed=True)[["mujer", "hombre"]].sum()
              .rename(columns={"mujer": "Mujeres", "hombre": "Hombres"}))


def participacion_mujeres_anual(df):
    g = df.groupby("anio")[["mujer", "hombre"]].sum()
    return (g["mujer"] / (g["mujer"] + g["hombre"]) * 100).rename("pct_mujeres")


ETIQUETAS = {
    "forma": "Forma del accidente", "agente": "Agente", "actividad": "Actividad económica",
    "parte_cuerpo": "Parte del cuerpo", "tramo_edad": "Tramo de edad",
    "tamano_empresa": "Tamaño de empresa", "nacionalidad": "Nacionalidad",
}


def calidad(df):
    """Porcentaje de accidentes sin información por columna y año (ponderado por total)."""
    filas = {}
    for col, etiqueta in ETIQUETAS.items():
        sin = df["total"].where(df[col].astype("string") == SIN_INFO, 0)
        filas[etiqueta] = sin.groupby(df["anio"]).sum() / df.groupby("anio")["total"].sum() * 100
    return pd.DataFrame(filas).T.round(1)


def solo_con_detalle(df):
    """Forma y agente solo están informados desde 2023 (ver config.ANIO_DETALLE)."""
    return df[df["anio"] >= config.ANIO_DETALLE]
