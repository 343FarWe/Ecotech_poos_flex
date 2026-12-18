# tests/test_apis.py
import sys
from pathlib import Path
from unittest.mock import Mock
import requests

SRC_DIR = Path(__file__).resolve().parent.parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from servicios.api_externa_service import ApiExternaService


def _respuesta_json(status_code, payload):
    resp = Mock()
    resp.status_code = status_code
    resp.json.return_value = payload
    return resp


def test_clima_usa_open_meteo_como_primaria(monkeypatch):
    def fake_get(url, **kwargs):
        assert "open-meteo" in url
        return _respuesta_json(
            200,
            {"current": {"temperature_2m": 19.5, "relative_humidity_2m": 62, "weather_code": 0}},
        )

    monkeypatch.setattr(requests, "get", fake_get)
    res = ApiExternaService.consultar_clima("La Serena")
    assert res["ok"] is True
    assert res["fuente"] == "Open-Meteo"
    assert res["temperatura_c"] == 19.5
    assert res["estado"] == "Despejado"


def test_clima_respalda_con_wttr_si_falla_open_meteo(monkeypatch):
    def fake_get(url, **kwargs):
        if "open-meteo" in url:
            raise requests.Timeout("Tiempo agotado")
        assert "La%20Serena" in url
        return _respuesta_json(
            200,
            {"current_condition": [{"temp_C": "18", "humidity": "70", "weatherDesc": [{"value": "Clear"}]}]},
        )

    monkeypatch.setattr(requests, "get", fake_get)
    res = ApiExternaService.consultar_clima("La Serena")
    assert res["ok"] is True
    assert "wttr.in" in res["fuente"]
    assert res["temperatura_c"] == 18.0


def test_clima_error_total_no_rompe_el_programa(monkeypatch):
    def fake_get(url, **kwargs):
        raise requests.ConnectionError("Sin red")

    monkeypatch.setattr(requests, "get", fake_get)
    res = ApiExternaService.consultar_clima("La Serena")
    assert res["ok"] is False
    assert "mensaje" in res


def test_indicadores_respalda_con_mindicador_si_falla_boostr(monkeypatch):
    def fake_get(url, **kwargs):
        if "boostr.cl" in url:
            return _respuesta_json(500, {})
        return _respuesta_json(200, {"serie": [{"valor": 950.25, "fecha": "2026-12-18T00:00:00.000Z"}]})

    monkeypatch.setattr(requests, "get", fake_get)
    res = ApiExternaService.consultar_indicadores()
    assert res["ok"] is True
    assert "mindicador.cl" in res["fuente"]
    assert set(res["indicadores"].keys()) == {"UF", "DOLAR", "EURO"}
    assert res["indicadores"]["DOLAR"]["valor"] == 950.25


def test_indicadores_primaria_boostr_ok(monkeypatch):
    def fake_get(url, **kwargs):
        assert "boostr.cl" in url
        return _respuesta_json(
            200,
            {
                "status": "success",
                "data": {
                    "uf": {"value": 39100.5, "date": "2026-12-18"},
                    "dolar": {"value": 945.2, "date": "2026-12-18"},
                    "euro": {"value": 1020.8, "date": "2026-12-18"},
                },
            },
        )

    monkeypatch.setattr(requests, "get", fake_get)
    res = ApiExternaService.consultar_indicadores()
    assert res["ok"] is True
    assert res["fuente"] == "Boostr API"
    assert res["indicadores"]["UF"]["valor"] == 39100.5