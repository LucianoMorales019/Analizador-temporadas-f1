"""Conversión de las respuestas de la API en tablas (DataFrames).

La API entrega todos los valores como texto y con varios niveles de
anidamiento. Este módulo los aplana en una fila por registro y convierte
los números, para que el análisis trabaje con tablas simples.
"""

import pandas as pd


def tabla_campeonato_pilotos(datos: dict) -> pd.DataFrame:
    """Arma la clasificación de pilotos: una fila por piloto."""
    filas = []
    for clasificado in _lista_clasificacion(datos, "DriverStandings"):
        piloto = clasificado["Driver"]
        equipos = [equipo["name"] for equipo in clasificado["Constructors"]]
        filas.append({
            "posicion": clasificado.get("position"),
            "piloto": f"{piloto['givenName']} {piloto['familyName']}",
            "codigo": piloto.get("code", ""),
            "nacionalidad": piloto["nationality"],
            "equipo": " / ".join(equipos),
            "puntos": clasificado["points"],
            "victorias": clasificado["wins"],
        })
    return _convertir_numeros(
        pd.DataFrame(filas), ["posicion", "puntos", "victorias"]
    )


def tabla_campeonato_constructores(datos: dict) -> pd.DataFrame:
    """Arma la clasificación de constructores: una fila por equipo."""
    filas = []
    for clasificado in _lista_clasificacion(datos, "ConstructorStandings"):
        equipo = clasificado["Constructor"]
        filas.append({
            "posicion": clasificado.get("position"),
            "equipo": equipo["name"],
            "nacionalidad": equipo["nationality"],
            "puntos": clasificado["points"],
            "victorias": clasificado["wins"],
        })
    return _convertir_numeros(
        pd.DataFrame(filas), ["posicion", "puntos", "victorias"]
    )


def _lista_clasificacion(datos: dict, clave: str) -> list:
    """Devuelve la lista de clasificados de una respuesta de campeonato.

    Si la temporada todavía no tiene carreras, la lista viene vacía.
    """
    clasificados = []
    for pagina in datos["paginas"]:
        listas = pagina["StandingsTable"]["StandingsLists"]
        if listas:
            clasificados.extend(listas[0][clave])
    return clasificados


def _convertir_numeros(tabla: pd.DataFrame, columnas: list) -> pd.DataFrame:
    """Convierte a número las columnas indicadas (la API envía texto)."""
    if tabla.empty:
        return tabla
    for columna in columnas:
        tabla[columna] = pd.to_numeric(tabla[columna], errors="coerce")
    return tabla
