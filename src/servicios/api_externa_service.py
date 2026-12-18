# src/servicios/api_externa_service.py
import requests


class ApiExternaService:
    TIMEOUT = 5

    @classmethod
    def consultar_clima(cls, ciudad: str) -> dict:
        """Consulta clima actual vía wttr.in (JSON sin API key)."""
        if not ciudad or not ciudad.strip():
            raise ValueError("Debe ingresar una ciudad válida.")
        ciudad_limpia = ciudad.strip()
        try:
            url = f"https://wttr.in/{ciudad_limpia}?format=j1"
            resp = requests.get(url, timeout=cls.TIMEOUT)
            if resp.status_code != 200:
                return {"ok": False, "mensaje": f"Servicio de clima respondió con estado {resp.status_code}."}
            data = resp.json()
            actual = data["current_condition"][0]
            return {
                "ok": True,
                "ciudad": ciudad_limpia,
                "temperatura_c": actual["temp_C"],
                "humedad": actual["humidity"],
                "estado": actual["weatherDesc"][0]["value"],
            }
        except (requests.RequestException, KeyError, ValueError):
            return {"ok": False, "mensaje": "No fue posible conectar con el servicio de clima en este momento."}

    @classmethod
    def consultar_dolar_clp(cls) -> dict:
        """Consulta valor del dólar observado desde mindicador.cl."""
        try:
            url = "https://mindicador.cl/api/dolar"
            resp = requests.get(url, timeout=cls.TIMEOUT)
            if resp.status_code != 200:
                return {"ok": False, "mensaje": f"API económica respondió con estado {resp.status_code}."}
            data = resp.json()
            ultimo = data["serie"][0]
            return {
                "ok": True,
                "moneda": "USD a CLP",
                "valor": ultimo["valor"],
                "fecha": ultimo["fecha"][:10],
            }
        except (requests.RequestException, KeyError, ValueError):
            return {"ok": False, "mensaje": "No fue posible consultar el tipo de cambio en este momento."}