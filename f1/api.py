"""Acceso a los datos de F1 de la API Jolpica-F1.

Por ahora solo valida la temporada pedida; las consultas a la API se
agregan en la siguiente etapa.
"""

from datetime import date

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
