"""Reporte de una temporada en formato Markdown.

Junta en un solo archivo el campeón, las tablas principales, los
gráficos y las conclusiones automáticas. Markdown se lee bien como texto
plano y GitHub lo muestra con formato, tablas e imágenes.
"""

from datetime import date
from pathlib import Path

import pandas as pd
from tabulate import tabulate

CARPETA_REPORTES = Path("reportes")
FILAS_POR_TABLA = 10
COLUMNAS_PILOTOS = ["posicion", "piloto", "equipo", "puntos", "victorias"]
COLUMNAS_CONSTRUCTORES = ["posicion", "equipo", "puntos", "victorias"]


def armar_reporte(temporada: int, datos: dict) -> str:
    """Arma el texto Markdown del reporte de la temporada.

    Args:
        temporada: año del reporte.
        datos: diccionario con las tablas y valores ya calculados:
            "pilotos", "constructores", "duelos", "posiciones" (DataFrames),
            "conclusiones" (lista de frases) y "graficos" (dict nombre ->
            ruta del PNG).
    """
    pilotos = datos["pilotos"]
    campeon = pilotos.iloc[0]
    graficos = datos["graficos"]
    en_curso = temporada == date.today().year

    secciones = [
        f"# Temporada {temporada} de Fórmula 1",
        f"Reporte generado el {date.today():%d/%m/%Y} por el Analizador de "
        "Temporadas de F1. Datos: API Jolpica-F1.",
        "## Líder del campeonato" if en_curso else "## Campeón",
        f"**{campeon['piloto']}** ({campeon['equipo']}) con "
        f"{campeon['puntos']:g} puntos y {campeon['victorias']} victorias.",
        "## Conclusiones",
        _lista_numerada(datos["conclusiones"]),
        "## Campeonato de pilotos",
        _tabla_markdown(pilotos[COLUMNAS_PILOTOS].head(FILAS_POR_TABLA)),
        "## Campeonato de constructores",
        _tabla_constructores(datos["constructores"]),
        "## Evolución de puntos",
        _imagen(graficos["evolucion"], "Puntos acumulados por ronda"),
        "## Duelo entre compañeros",
        "Solo se cuentan las carreras que terminaron los dos.",
        _tabla_markdown(datos["duelos"]),
        _imagen(graficos["duelos"], "Duelo entre compañeros"),
        "## Posiciones ganadas en carrera",
        _tabla_markdown(datos["posiciones"].head(FILAS_POR_TABLA)),
        _imagen(graficos["largada_llegada"], "Largada contra llegada"),
    ]
    return "\n\n".join(secciones) + "\n"


def guardar_reporte(texto: str, temporada: int) -> Path:
    """Guarda el reporte como reportes/reporte_<temporada>.md."""
    CARPETA_REPORTES.mkdir(exist_ok=True)
    ruta = CARPETA_REPORTES / f"reporte_{temporada}.md"
    ruta.write_text(texto, encoding="utf-8")
    return ruta


def _tabla_markdown(tabla: pd.DataFrame) -> str:
    """Convierte un DataFrame en una tabla Markdown."""
    return tabulate(tabla, headers="keys", tablefmt="github",
                    showindex=False)


def _tabla_constructores(constructores: pd.DataFrame) -> str:
    """Tabla de constructores, o un aviso si la temporada no la tiene.

    El campeonato de constructores empezó en 1958: antes la API lo
    devuelve vacío.
    """
    if constructores.empty:
        return "No hubo campeonato de constructores (empezó en 1958)."
    return _tabla_markdown(constructores[COLUMNAS_CONSTRUCTORES])


def _lista_numerada(frases: list) -> str:
    """Convierte una lista de frases en una lista numerada de Markdown."""
    return "\n".join(f"{numero}. {frase}"
                     for numero, frase in enumerate(frases, start=1))


def _imagen(ruta: Path, descripcion: str) -> str:
    """Devuelve el enlace Markdown a un gráfico, relativo a reportes/."""
    return f"![{descripcion}](../{ruta.as_posix()})"
