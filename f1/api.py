"""Consultas a la API Jolpica-F1.

Jolpica-F1 es la sucesora gratuita de la API Ergast. Este módulo es el
único que se conecta a internet: el resto del programa recibe los datos
ya descargados.

Decisiones de diseño:
    - Paginación: la API devuelve como máximo 100 filas por consulta,
      por lo que se piden páginas hasta completar el total.
    - Pausa entre consultas para respetar el límite de la API
      (4 consultas por segundo).
"""

import logging
import time
from datetime import date

import requests

URL_BASE = "https://api.jolpi.ca/ergast/f1"
USER_AGENT = "AnalizadorTemporadasF1/0.1 (proyecto educativo)"
TIEMPO_ESPERA_SEGUNDOS = 10
LIMITE_POR_PAGINA = 100
PAUSA_ENTRE_CONSULTAS = 0.3
PRIMERA_TEMPORADA = 1950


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
    validar_temporada(temporada)
    paginas = _descargar_todas_las_paginas(temporada, "driverStandings")
    return {"paginas": paginas}


def obtener_campeonato_constructores(temporada: int) -> dict:
    """Devuelve la clasificación de constructores de una temporada."""
    validar_temporada(temporada)
    paginas = _descargar_todas_las_paginas(
        temporada, "constructorStandings"
    )
    return {"paginas": paginas}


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
    """Envía la petición HTTP a la API.

    Raises:
        ErrorAPI: si no hay conexión o se agota el tiempo de espera.
    """
    try:
        return requests.get(
            url,
            params=parametros,
            headers={"User-Agent": USER_AGENT},
            timeout=TIEMPO_ESPERA_SEGUNDOS,
        )
    except requests.exceptions.RequestException as error:
        logging.error(f"Sin conexión con la API: {error}")
        raise ErrorAPI(
            "No se pudo conectar con la API. Revise su conexión."
        ) from error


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


if __name__ == "__main__":
    datos = obtener_campeonato_pilotos(2024)
    print(f"Páginas descargadas: {len(datos['paginas'])}")
    print(f"Pilotos en la clasificación: {datos['paginas'][0]['total']}")
