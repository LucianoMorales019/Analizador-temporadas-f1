"""Pruebas de las métricas, con resultados calculados a mano."""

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
