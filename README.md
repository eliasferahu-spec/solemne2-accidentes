# Accidentes laborales por región · Solemne II

Taller de Programación (FITO9017), Universidad San Sebastián. Fernando Ahumada, Grupo 4.

App web en Streamlit que consulta por GET la API pública de datos.gob.cl, limpia los datos de accidentes del trabajo y de trayecto informados por la SUSESO y los muestra con filtros, indicadores y gráficos.

- Dataset: [Número accidentes del trabajo y de trayecto](https://datos.gob.cl/dataset/numero-accidentes-del-trabajo-y-de-trayecto) (SUSESO, licencia CC BY)
- Endpoint: `GET https://datos.gob.cl/api/3/action/datastore_search`
- `resource_id`: `15014f8e-db85-48ea-ae21-e60a7bc15eb9`
- Ejemplo de respuesta real (5 registros): `data/ejemplo_respuesta_api.json`

Ejemplo de consulta:

```
https://datos.gob.cl/api/3/action/datastore_search?resource_id=15014f8e-db85-48ea-ae21-e60a7bc15eb9&limit=5&filters={"Region":"De Antofagasta","Ano":[2024]}
```

App publicada: https://rgn9lsgsop53torrhhimpq.streamlit.app/

## Estructura

```
solemne2/
├── app.py                  # interfaz: filtros, KPIs, pestañas
├── charts.py               # gráficos matplotlib
├── processing.py           # limpieza, KPIs, agregaciones
├── data_loader.py          # GET a la API, paginación, errores, caché
├── config.py               # URL, resource_id, timeouts, topes
├── data/
│   ├── respaldo_antofagasta_2021_2026.json.gz   # respaldo si el portal falla
│   └── ejemplo_respuesta_api.json               # forma de la respuesta de la API
├── scripts/
│   └── actualizar_respaldo.py  # regenera el respaldo desde la API
├── tests/
│   ├── test_data_loader.py     # simula timeouts, HTTP 500, HTML, paginación
│   └── test_processing.py      # limpieza y KPIs
├── .streamlit/config.toml
└── requirements.txt
```

El contrato entre módulos es simple: `data_loader` entrega un DataFrame crudo, `processing` lo devuelve limpio y `charts` recibe tablas ya calculadas.

## Correr en local

Requiere Python 3.10 o superior.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    |   macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

Se abre en http://localhost:8501. Para correr las pruebas: `pip install pytest` y luego `python -m pytest -q`.

Si no hay internet o el portal está caído, la app usa sola el respaldo y lo avisa arriba. En la barra lateral, «Opciones de revisión» permite forzar el respaldo para la presentación.

## Subir a Streamlit Community Cloud

1. Subir esta carpeta a un repositorio público de GitHub (con `data/` incluido).
2. Entrar a https://share.streamlit.io con la cuenta de GitHub y elegir **Create app**.
3. Seleccionar el repositorio, la rama `main` y `app.py` como archivo principal. En *Advanced settings* elegir Python 3.12.
4. **Deploy**. La primera vez demora un par de minutos instalando `requirements.txt`.
5. Copiar la URL pública (termina en `.streamlit.app`) y pegarla en el informe y en el póster.

Cada `git push` a `main` actualiza la app publicada. Si la app pasa varios días sin visitas, Streamlit la suspende; basta con abrirla y apretar el botón para despertarla, así que conviene entrar unos minutos antes de la revisión.

## Decisiones técnicas

- **Filtro en el servidor.** La tabla completa tiene más de 1,3 millones de filas. Se pide solo la región y los años elegidos, en páginas de 10.000.
- **Conteo antes de descargar.** Una consulta con `limit=0` da el total. Si pasa de 100.000 filas (Región Metropolitana con varios años), la app pide acotar el rango en vez de bajar cientos de MB.
- **Caché de 6 horas** solo para descargas exitosas. Si la API falla, el siguiente intento vuelve a probarla.
- **Respaldo local** comprimido (~400 KB, Antofagasta 2021–2026, 36.983 registros), descargado de la misma API el 21-12-2026.
