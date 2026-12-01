"""Pruebas del módulo api que no necesitan internet."""

import json

import pytest

from f1 import api


def test_rechaza_temporadas_fuera_de_rango():
    with pytest.raises(ValueError):
        api.validar_temporada(1949)
    api.validar_temporada(2024)


def test_usa_la_cache_sin_conectarse(tmp_path, monkeypatch):
    monkeypatch.setattr(api, "CARPETA_CACHE", tmp_path)
    guardado = {"paginas": [{"total": "0"}]}
    (tmp_path / "2010_results.json").write_text(json.dumps(guardado))

    def sin_internet(*args, **kwargs):
        raise AssertionError("No debería consultar la API")

    monkeypatch.setattr(api.requests, "get", sin_internet)
    assert api.obtener_resultados(2010) == guardado


def test_error_de_conexion_se_convierte_en_error_api(tmp_path, monkeypatch):
    monkeypatch.setattr(api, "CARPETA_CACHE", tmp_path)
    monkeypatch.setattr(api.time, "sleep", lambda segundos: None)

    def falla(*args, **kwargs):
        raise api.requests.exceptions.ConnectionError("sin red")

    monkeypatch.setattr(api.requests, "get", falla)
    with pytest.raises(api.ErrorAPI):
        api.obtener_resultados(2010)


def test_reintenta_si_la_api_tarda(tmp_path, monkeypatch):
    monkeypatch.setattr(api, "CARPETA_CACHE", tmp_path)
    monkeypatch.setattr(api.time, "sleep", lambda segundos: None)
    intentos = []

    class Respuesta:
        """Respuesta falsa que imita a la de requests."""

        status_code = 200

        def json(self):
            """Devuelve una respuesta vacía con la forma de la API."""
            return {"MRData": {"total": "0", "RaceTable": {"Races": []}}}

    def lenta_y_despues_responde(*args, **kwargs):
        intentos.append(1)
        if len(intentos) < 3:
            raise api.requests.exceptions.ReadTimeout("tardó demasiado")
        return Respuesta()

    monkeypatch.setattr(api.requests, "get", lenta_y_despues_responde)
    api.obtener_resultados(2010)
    assert len(intentos) == 3


def test_cache_danada_se_vuelve_a_descargar(tmp_path, monkeypatch):
    monkeypatch.setattr(api, "CARPETA_CACHE", tmp_path)
    (tmp_path / "2010_results.json").write_text('{"paginas": [')
    descargado = {"total": "0", "RaceTable": {"Races": []}}
    monkeypatch.setattr(api, "_consultar", lambda *args: descargado)
    assert api.obtener_resultados(2010) == {"paginas": [descargado]}
