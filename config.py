"""Parámetros compartidos. Si cambia el recurso en datos.gob.cl, se toca solo este archivo."""
from pathlib import Path

# Endpoint CKAN de datos.gob.cl (verificado el 21-12-2026).
# Dataset: "Número accidentes del trabajo y de trayecto" (SUSESO)
# https://datos.gob.cl/dataset/numero-accidentes-del-trabajo-y-de-trayecto
API_URL = "https://datos.gob.cl/api/3/action/datastore_search"
RESOURCE_ID = "15014f8e-db85-48ea-ae21-e60a7bc15eb9"
DATASET_URL = "https://datos.gob.cl/dataset/numero-accidentes-del-trabajo-y-de-trayecto"

# (conexión, lectura). La lectura es larga porque una región completa puede pesar varios MB.
TIMEOUT = (5, 40)
# CKAN corta en 32.000 filas por respuesta; 10.000 deja páginas más livianas y reintentos más baratos.
PAGE_SIZE = 10_000
# Cada 10.000 filas pesan ~5 MB en JSON. La RM completa 2021-2026 supera las 450.000 filas
# y revienta la memoria de Streamlit Community Cloud (~1 GB), así que se pone un tope.
MAX_FILAS = 100_000
CACHE_TTL = 6 * 60 * 60  # el portal se actualiza mensualmente, 6 h es más que suficiente

BASE_DIR = Path(__file__).parent
RESPALDO = BASE_DIR / "data" / "respaldo_antofagasta_2021_2026.json.gz"
REGION_RESPALDO = "De Antofagasta"

# Nombres tal como vienen en la API (con el prefijo "De"/"Del").
REGIONES = [
    "De Arica y Parinacota", "De Tarapacá", "De Antofagasta", "De Atacama",
    "De Coquimbo", "De Valparaíso", "De Metropolitana de Santiago",
    "Del Libertador Gral. Bdo. O'higgins", "Del Maule", "De Ñuble", "Del Biobío",
    "De La Araucanía", "De Los Ríos", "De Los Lagos",
    "De Aysén del Gral. Carlos Ibañez del Campo",
    "De Magallanes y la Antártica Chilena",
]

ANIO_MIN, ANIO_MAX = 2015, 2026
# Hasta 2020 la SUSESO publicó boletines agregados; desde 2021 son registros administrativos.
ANIO_REGISTROS = 2021
# Forma y agente del accidente vienen vacíos ("Sin Información") en 2021-2022.
ANIO_DETALLE = 2023
