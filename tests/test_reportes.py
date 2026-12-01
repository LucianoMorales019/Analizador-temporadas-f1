"""Pruebas del armado del reporte Markdown."""

from pathlib import Path

import pandas as pd

from f1 import reportes


def datos_minimos(constructores: pd.DataFrame) -> dict:
    """Arma el diccionario que recibe armar_reporte() con datos chicos."""
    pilotos = pd.DataFrame({
        "posicion": [1, 2], "piloto": ["Ana Alfa", "Caro Gama"],
        "equipo": ["Rojo", "Azul"], "puntos": [75, 66],
        "victorias": [2, 1],
    })
    return {
        "pilotos": pilotos,
        "constructores": constructores,
        "duelos": pd.DataFrame(),
        "posiciones": pd.DataFrame(),
        "conclusiones": ["Primera conclusión."],
        "graficos": {nombre: Path(f"graficos/{nombre}.png")
                     for nombre in ("evolucion", "duelos",
                                    "largada_llegada")},
    }


def test_reporte_sin_campeonato_de_constructores():
    # Antes de 1958 no hubo campeonato de constructores.
    texto = reportes.armar_reporte(1955, datos_minimos(pd.DataFrame()))
    assert "No hubo campeonato de constructores" in texto
    assert "1. Primera conclusión." in texto
