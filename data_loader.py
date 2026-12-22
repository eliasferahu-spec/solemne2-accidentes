"""Descarga desde la API de datos.gob.cl con respaldo local."""
import gzip
import json

import pandas as pd
import requests
import streamlit as st

import config


class ApiError(Exception):
    """Cualquier falla del portal que deba activar el respaldo."""


class ConsultaMuyGrande(Exception):
    """El filtro pide más filas de las que conviene bajar. No activa el respaldo:
    el portal funciona, lo que hay que hacer es acotar los años."""


def _get_pagina(params):
    try:
        resp = requests.get(config.API_URL, params=params, timeout=config.TIMEOUT)
        resp.raise_for_status()
    except requests.exceptions.Timeout as e:
        raise ApiError("el portal no respondió dentro del tiempo límite") from e
    except requests.exceptions.HTTPError as e:
        raise ApiError(f"el portal respondió con error HTTP {resp.status_code}") from e
    except requests.exceptions.RequestException as e:
        raise ApiError("no se pudo conectar con datos.gob.cl") from e

    # En mantención el portal a veces devuelve una página HTML con código 200.
    try:
        payload = resp.json()
    except ValueError as e:
        raise ApiError("la respuesta no venía en formato JSON") from e

    if not payload.get("success"):
        raise ApiError(f"la API rechazó la consulta: {payload.get('error')}")
    return payload["result"]


def descargar_api(region, anios):
    """GET paginado a datastore_search, filtrando en el servidor por región y años."""
    base = {
        "resource_id": config.RESOURCE_ID,
        "filters": json.dumps({"Region": region, "Ano": list(anios)}, ensure_ascii=False),
    }
    # Primero solo el conteo (limit=0) para no bajar 5 MB y recién ahí descubrir que son 400 mil filas.
    total = _get_pagina({**base, "limit": 0}).get("total", 0)
    if total > config.MAX_FILAS:
        raise ConsultaMuyGrande(total)

    registros, offset = [], 0
    while offset < total:
        lote = _get_pagina({**base, "limit": config.PAGE_SIZE, "offset": offset}).get("records", [])
        if not lote:
            break
        registros.extend(lote)
        offset += config.PAGE_SIZE

    if not registros:
        raise ApiError("la API respondió, pero sin registros para ese filtro")
    return registros


# Solo se cachea la descarga exitosa: st.cache_data no guarda excepciones,
# así que si el portal falla una vez, el siguiente intento vuelve a probar la API.
@st.cache_data(ttl=config.CACHE_TTL, show_spinner="Consultando datos.gob.cl...")
def _api_cacheada(region, anios):
    return pd.DataFrame(descargar_api(region, anios))


@st.cache_data
def _respaldo_completo():
    with gzip.open(config.RESPALDO, "rt", encoding="utf-8") as f:
        return pd.DataFrame(json.load(f))


def cargar_datos(region, anios, forzar_respaldo=False):
    """Devuelve (df_crudo, fuente, aviso). fuente es 'api' o 'respaldo'."""
    anios = tuple(sorted(anios))
    aviso = None
    if not forzar_respaldo:
        try:
            return _api_cacheada(region, anios), "api", None
        except ApiError as e:
            aviso = f"No se pudo usar la API ({e}). Se muestran los datos del respaldo local."
    else:
        aviso = "Modo respaldo activado manualmente."

    df = _respaldo_completo()
    if region != config.REGION_RESPALDO:
        aviso += " El respaldo solo incluye la Región de Antofagasta."
    df = df[df["Ano"].isin(anios)]
    return df.copy(), "respaldo", aviso
