"""Pruebas de las métricas, con resultados calculados a mano."""

import pandas as pd

from f1 import analisis, procesamiento
from tests.datos_prueba import CARRERAS, SPRINTS, respuesta

RESULTADOS = procesamiento.tabla_resultados(respuesta(CARRERAS))
SPRINTS_TABLA = procesamiento.tabla_sprints(
    respuesta(SPRINTS, "SprintResults"))


def test_puntos_acumulados_suman_sprints():
    acumulados = analisis.puntos_acumulados(RESULTADOS, SPRINTS_TABLA)
    # Ana: 18 + 25 + 25 de carreras + 7 del sprint = 75
    assert acumulados.loc[3, "Ana Alfa"] == 75
    assert acumulados.columns[0] == "Ana Alfa"


def test_ronda_desde_la_que_lidera_el_campeon():
    acumulados = analisis.puntos_acumulados(RESULTADOS, SPRINTS_TABLA)
    # Tras la ronda 1: Caro 25, Ana 18. Tras la 2 (con sprint): Caro 51,
    # Ana 50. Tras la 3: Ana 75, Caro 66 → Ana lidera desde la ronda 3.
    assert analisis.ronda_liderazgo_definitivo(acumulados) == 3


def test_duelos_ignoran_abandonos():
    duelos = analisis.duelos_companeros(RESULTADOS)
    azul = duelos[duelos["equipo"] == "Azul"].iloc[0]
    # Dani abandonó en la ronda 1: solo cuentan las rondas 2 y 3.
    assert azul["carreras"] == 2
    assert (azul["delante_1"], azul["delante_2"]) == (2, 0)


def test_posiciones_ganadas_descartan_largada_desde_boxes():
    tabla = analisis.posiciones_ganadas(RESULTADOS).set_index("piloto")
    # Dani: ronda 1 abandonó, ronda 2 largó de boxes → solo la ronda 3.
    assert tabla.loc["Dani Delta", "carreras"] == 1
    # Ana: 1→2 (−1), 3→1 (+2), 1→1 (0) = +1
    assert tabla.loc["Ana Alfa", "total"] == 1


def test_estadisticas_de_un_piloto():
    resumen = analisis.estadisticas_piloto(RESULTADOS, "Dani Delta")
    assert resumen["carreras"] == 3
    assert resumen["abandonos"] == 1
    assert resumen["llegada mediana"] == 3.5


def test_correlacion_perfecta_si_todos_terminan_donde_largan():
    iguales = RESULTADOS.assign(largada=RESULTADOS["llegada"])
    assert analisis.correlacion_largada_llegada(iguales) == 1.0


def test_duelo_mas_desparejo():
    duelos = analisis.duelos_companeros(RESULTADOS)
    duelo = analisis.duelo_mas_desparejo(duelos, minimo_carreras=1)
    # Rojo: Ana delante de Beto en las 3 carreras (3 de 3).
    assert (duelo["ganador"], duelo["a_favor"], duelo["carreras"]) == (
        "Ana Alfa", 3, 3)


def test_conclusiones_mencionan_al_campeon_y_su_ventaja():
    acumulados = analisis.puntos_acumulados(RESULTADOS, SPRINTS_TABLA)
    analizado = {
        "acumulados": acumulados,
        "duelos": analisis.duelos_companeros(RESULTADOS),
        "posiciones": analisis.posiciones_ganadas(RESULTADOS),
        "correlacion": 0.5,
    }
    pilotos = pd.DataFrame({"piloto": ["Ana Alfa", "Caro Gama"],
                            "puntos": [75, 66]})
    conclusiones = analisis.conclusiones_temporada(2023, pilotos, analizado)
    # Ana 75, Caro 66 → 9 puntos de ventaja; lidera desde la ronda 3.
    assert conclusiones[0].startswith("Ana Alfa ganó el campeonato con 75")
    assert "9 más que Caro Gama" in conclusiones[0]
    assert "desde la ronda 3" in conclusiones[0]


def test_conclusiones_usan_el_campeon_oficial():
    # Con descartes (hasta 1990) el que más sumó puede no ser el campeón:
    # la conclusión tiene que nombrar al campeón oficial.
    acumulados = analisis.puntos_acumulados(RESULTADOS, SPRINTS_TABLA)
    analizado = {
        "acumulados": acumulados,
        "duelos": analisis.duelos_companeros(RESULTADOS),
        "posiciones": analisis.posiciones_ganadas(RESULTADOS),
        "correlacion": 0.5,
    }
    pilotos = pd.DataFrame({"piloto": ["Caro Gama", "Ana Alfa"],
                            "puntos": [60, 58]})
    conclusiones = analisis.conclusiones_temporada(1988, pilotos, analizado)
    assert conclusiones[0].startswith("Caro Gama ganó el campeonato")
    assert "ronda" not in conclusiones[0]
