"""Pruebas de la conversión de respuestas JSON a tablas."""

from f1 import procesamiento
from tests.datos_prueba import CARRERAS, SPRINTS, respuesta


def test_una_fila_por_piloto_y_carrera():
    tabla = procesamiento.tabla_resultados(respuesta(CARRERAS))
    assert len(tabla) == 12
    assert tabla["ronda"].nunique() == 3


def test_convierte_texto_a_numero():
    tabla = procesamiento.tabla_resultados(respuesta(CARRERAS))
    assert tabla["puntos"].sum() == 198
    assert tabla["llegada"].dtype.kind == "i"


def test_marca_a_quien_no_termino():
    tabla = procesamiento.tabla_resultados(respuesta(CARRERAS))
    abandonos = tabla[~tabla["clasificado"]]
    assert list(abandonos["piloto"]) == ["Dani Delta"]


def test_une_carreras_repartidas_en_varias_paginas():
    pagina_1 = respuesta({1: CARRERAS[1][:2]})["paginas"][0]
    pagina_2 = respuesta({1: CARRERAS[1][2:]})["paginas"][0]
    tabla = procesamiento.tabla_resultados({"paginas": [pagina_1, pagina_2]})
    assert len(tabla) == 4


def test_sprints_vacios_antes_de_2021():
    assert procesamiento.tabla_sprints({"paginas": []}).empty
    assert len(procesamiento.tabla_sprints(
        respuesta(SPRINTS, "SprintResults"))) == 2
