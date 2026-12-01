"""Consultas a la API Jolpica-F1 con caché local en archivos JSON.

Jolpica-F1 es la sucesora gratuita de la API Ergast. Este módulo es el
único que se conecta a internet: el resto del programa recibe los datos
ya descargados.

Decisiones de diseño:
    - Caché en disco: los datos de temporadas terminadas no cambian, así
      que se descargan una sola vez. La temporada en curso se renueva
      cada cierto tiempo porque suma carreras nuevas.
    - Paginación: la API devuelve como máximo 100 filas por consulta,
      por lo que se piden páginas hasta completar el total.
    - Pausa entre consultas para respetar el límite de la API
      (4 consultas por segundo).
    - Reintentos: si la API tarda o la conexión se corta, se vuelve a
      intentar hasta 3 veces, esperando un poco más cada vez.
"""

import json
import logging
import time
from datetime import date, datetime, timedelta
from pathlib import Path

import requests

URL_BASE = "https://api.jolpi.ca/ergast/f1"
USER_AGENT = "AnalizadorTemporadasF1/0.1 (proyecto educativo)"
TIEMPO_ESPERA_SEGUNDOS = 30
INTENTOS = 3
ESPERA_ENTRE_INTENTOS = 2
LIMITE_POR_PAGINA = 100
PAUSA_ENTRE_CONSULTAS = 0.3
PRIMERA_TEMPORADA = 1950
PRIMERA_TEMPORADA_CON_SPRINTS = 2021

CARPETA_CACHE = Path("data/cache")
VIGENCIA_TEMPORADA_EN_CURSO = timedelta(hours=12)


class ErrorAPI(Exception):
    """Error al obtener datos de la API (red, límite de consultas, etc.)."""


def validar_temporada(temporada: int) -> None:
    """Verifica que la temporada esté entre 1950 y el año actual.

    Raises:
        ValueError: si la temporada está fuera de ese rango.
    """
    anio_actual = date.today().year
    if not PRIMERA_TEMPORADA <= temporada <= anio_actual:
        raise ValueError(
            f"La temporada debe estar entre {PRIMERA_TEMPORADA} "
            f"y {anio_actual}."
        )


def obtener_campeonato_pilotos(temporada: int) -> dict:
    """Devuelve la clasificación de pilotos (al día si está en curso)."""
    return _obtener_con_cache(temporada, "driverStandings")


def obtener_campeonato_constructores(temporada: int) -> dict:
    """Devuelve la clasificación de constructores de una temporada."""
    return _obtener_con_cache(temporada, "constructorStandings")


def obtener_resultados(temporada: int) -> dict:
    """Devuelve los resultados de todas las carreras de una temporada."""
    return _obtener_con_cache(temporada, "results")


def obtener_sprints(temporada: int) -> dict:
    """Devuelve los resultados de las carreras sprint (existen desde 2021).

    Para temporadas anteriores no consulta la API: devuelve una respuesta
    vacía con la misma forma que las demás.
    """
    validar_temporada(temporada)
    if temporada < PRIMERA_TEMPORADA_CON_SPRINTS:
        return {"paginas": []}
    return _obtener_con_cache(temporada, "sprint")


def _obtener_con_cache(temporada: int, recurso: str) -> dict:
    """Busca el recurso en la caché y, si no está vigente, lo descarga.

    Returns:
        Diccionario con la clave "paginas": la lista de respuestas
        "MRData" tal como las entrega la API.
    """
    validar_temporada(temporada)
    ruta = CARPETA_CACHE / f"{temporada}_{recurso}.json"

    if _cache_vigente(ruta, temporada):
        datos = _leer_cache(ruta)
        if datos is not None:
            return datos

    datos = {"paginas": _descargar_todas_las_paginas(temporada, recurso)}
    _guardar_cache(ruta, datos)
    return datos


def _cache_vigente(ruta: Path, temporada: int) -> bool:
    """Indica si el archivo de caché existe y sigue siendo válido."""
    if not ruta.exists():
        return False
    if temporada < date.today().year:
        return True
    modificado = datetime.fromtimestamp(ruta.stat().st_mtime)
    return datetime.now() - modificado < VIGENCIA_TEMPORADA_EN_CURSO


def _leer_cache(ruta: Path) -> dict | None:
    """Lee un archivo de caché; devuelve None si está dañado.

    Un archivo puede quedar cortado si el programa se cerró mientras lo
    guardaba. En ese caso se ignora y los datos se vuelven a descargar.
    """
    try:
        with open(ruta, encoding="utf-8") as archivo:
            datos = json.load(archivo)
    except json.JSONDecodeError:
        logging.warning(f"Caché dañada, se descarga de nuevo: {ruta}")
        return None
    logging.info(f"Caché usada: {ruta}")
    return datos


def _guardar_cache(ruta: Path, datos: dict) -> None:
    """Guarda los datos descargados en un archivo JSON."""
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with open(ruta, "w", encoding="utf-8") as archivo:
        json.dump(datos, archivo, ensure_ascii=False, indent=2)
    logging.info(f"Caché guardada: {ruta}")


def _descargar_todas_las_paginas(temporada: int, recurso: str) -> list:
    """Descarga todas las páginas de un recurso hasta completar el total."""
    paginas = []
    desplazamiento = 0
    total = None

    while total is None or desplazamiento < total:
        if paginas:
            time.sleep(PAUSA_ENTRE_CONSULTAS)
        pagina = _consultar(temporada, recurso, desplazamiento)
        paginas.append(pagina)
        total = int(pagina["total"])
        desplazamiento += LIMITE_POR_PAGINA

    logging.info(
        f"Descargado {recurso} {temporada}: {total} filas, "
        f"{len(paginas)} página(s)"
    )
    return paginas


def _consultar(temporada: int, recurso: str, desplazamiento: int) -> dict:
    """Pide una página del recurso y devuelve el contenido de "MRData"."""
    url = f"{URL_BASE}/{temporada}/{recurso}.json"
    parametros = {"limit": LIMITE_POR_PAGINA, "offset": desplazamiento}
    respuesta = _hacer_peticion(url, parametros)
    return _leer_respuesta(respuesta, url)


def _hacer_peticion(url: str, parametros: dict) -> requests.Response:
    """Envía la petición HTTP a la API, con reintentos si falla la red.

    Raises:
        ErrorAPI: si después de todos los intentos la API no respondió.
    """
    for intento in range(1, INTENTOS + 1):
        try:
            return requests.get(
                url,
                params=parametros,
                headers={"User-Agent": USER_AGENT},
                timeout=TIEMPO_ESPERA_SEGUNDOS,
            )
        except (requests.exceptions.Timeout,
                requests.exceptions.ConnectionError) as error:
            logging.warning(
                f"Intento {intento} de {INTENTOS} fallido: {error}")
            ultimo_error = error
            if intento < INTENTOS:
                time.sleep(ESPERA_ENTRE_INTENTOS * intento)

    logging.error(f"Sin respuesta de la API tras {INTENTOS} intentos.")
    if isinstance(ultimo_error, requests.exceptions.Timeout):
        mensaje = "La API tardó demasiado en responder. Reintente en un rato."
    else:
        mensaje = "No se pudo conectar con la API. Revise su conexión."
    raise ErrorAPI(mensaje) from ultimo_error


def _leer_respuesta(respuesta: requests.Response, url: str) -> dict:
    """Valida el código HTTP y extrae el contenido "MRData" del JSON.

    Raises:
        ErrorAPI: si se superó el límite de consultas, hubo otro error
            HTTP o la respuesta no tiene el formato esperado.
    """
    if respuesta.status_code == 429:
        logging.warning("Límite de consultas de la API superado.")
        raise ErrorAPI("Demasiadas consultas. Espere un minuto y reintente.")
    if respuesta.status_code != 200:
        logging.error(f"Respuesta HTTP {respuesta.status_code}: {url}")
        raise ErrorAPI(f"La API respondió con error {respuesta.status_code}.")

    try:
        return respuesta.json()["MRData"]
    except (ValueError, KeyError) as error:
        logging.error(f"Respuesta con formato inesperado: {url}")
        raise ErrorAPI(
            "La API devolvió datos con formato inesperado."
        ) from error
