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


def tabla_resultados(datos: dict) -> pd.DataFrame:
    """Arma los resultados de la temporada: una fila por piloto y carrera.

    Una misma carrera puede quedar repartida entre dos páginas de la API;
    como cada fila es un resultado individual, alcanza con recorrerlas
    todas en orden.
    """
    return _tabla_de_resultados(datos, "Results")


def tabla_sprints(datos: dict) -> pd.DataFrame:
    """Arma los resultados de las carreras sprint: una fila por piloto.

    Las temporadas anteriores a 2021 no tienen sprints: la tabla queda
    vacía.
    """
    return _tabla_de_resultados(datos, "SprintResults")


def _tabla_de_resultados(datos: dict, clave: str) -> pd.DataFrame:
    """Recorre todas las páginas y junta los resultados de la clave dada."""
    filas = []
    for pagina in datos["paginas"]:
        for carrera in pagina["RaceTable"]["Races"]:
            for resultado in carrera.get(clave, []):
                filas.append(_fila_resultado(carrera, resultado))
    return _convertir_numeros(
        pd.DataFrame(filas), ["ronda", "largada", "llegada", "puntos"]
    )


def _fila_resultado(carrera: dict, resultado: dict) -> dict:
    """Extrae los campos de interés de un resultado individual."""
    piloto = resultado["Driver"]
    return {
        "ronda": carrera["round"],
        "carrera": carrera["raceName"],
        "fecha": carrera["date"],
        "piloto": f"{piloto['givenName']} {piloto['familyName']}",
        "codigo": piloto.get("code") or piloto["familyName"][:3].upper(),
        "equipo": resultado["Constructor"]["name"],
        "largada": resultado["grid"],
        "llegada": resultado["position"],
        "puntos": resultado["points"],
        "estado": resultado["status"],
        "clasificado": _fue_clasificado(resultado),
    }


def _fue_clasificado(resultado: dict) -> bool:
    """Indica si el piloto terminó clasificado en la carrera.

    La API marca con una letra a quien no terminó (R: abandono,
    D: descalificado, W: no largó, etc.) y con un número a los demás.
    """
    return resultado.get("positionText", resultado["position"]).isdigit()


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
