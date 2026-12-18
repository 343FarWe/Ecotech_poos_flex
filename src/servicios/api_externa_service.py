# src/servicios/api_externa_service.py
import math
from urllib.parse import quote
import requests


class ApiExternaService:
    TIMEOUT = (3, 5)
    MAX_CIUDAD = 100
    URL_OPEN_METEO = "https://api.open-meteo.com/v1/forecast"
    URL_BOOSTR = "https://api.boostr.cl/economy/indicators.json"
    URL_MINDICADOR = "https://mindicador.cl/api"

    ESTADOS_WMO = {
        0: "Despejado", 1: "Mayormente despejado", 2: "Parcialmente nublado",
        3: "Nublado", 45: "Niebla", 48: "Niebla con escarcha",
        51: "Llovizna ligera", 53: "Llovizna", 55: "Llovizna intensa",
        61: "Lluvia ligera", 63: "Lluvia", 65: "Lluvia fuerte",
        71: "Nieve ligera", 73: "Nieve", 75: "Nieve fuerte",
        80: "Chubascos ligeros", 81: "Chubascos", 82: "Chubascos fuertes",
        95: "Tormenta", 96: "Tormenta con granizo", 99: "Tormenta con granizo fuerte",
    }

    CIUDADES_CHILE = {
        "arica": (-18.4783, -70.3126),
        "iquique": (-20.2307, -70.1357),
        "antofagasta": (-23.6509, -70.3975),
        "copiapo": (-27.3668, -70.3323),
        "la serena": (-29.9027, -71.2519),
        "coquimbo": (-29.9533, -71.3395),
        "valparaiso": (-33.0472, -71.6127),
        "viña del mar": (-33.0245, -71.5518),
        "santiago": (-33.4489, -70.6693),
        "concepcion": (-36.8201, -73.0444),
        "temuco": (-38.7359, -72.5904),
        "puerto montt": (-41.4693, -72.9424),
        "punta arenas": (-53.1638, -70.9171),
    }

    @staticmethod
    def _validar_http(respuesta):
        codigo = respuesta.status_code
        if codigo == 200:
            return
        if codigo == 404:
            raise ValueError("Recurso no encontrado (404).")
        if codigo >= 500:
            raise ValueError(f"Error interno en la API externa ({codigo}).")
        raise ValueError(f"Código HTTP inesperado ({codigo}).")

    @staticmethod
    def _es_numero_finito(valor) -> bool:
        return isinstance(valor, (int, float)) and not isinstance(valor, bool) and math.isfinite(valor)

    @classmethod
    def _normalizar_ciudad(cls, ciudad: str) -> str:
        tabla = str.maketrans("áéíóúÁÉÍÓÚ", "aeiouAEIOU")
        return ciudad.strip().lower().translate(tabla)

    # --- CLIMA: Open-Meteo (primaria) + wttr.in (respaldo) ---

    @classmethod
    def _clima_open_meteo(cls, ciudad: str, lat: float, lon: float) -> dict:
        resp = requests.get(
            cls.URL_OPEN_METEO,
            params={
                "latitude": lat,
                "longitude": lon,
                "current": "temperature_2m,relative_humidity_2m,weather_code",
            },
            timeout=cls.TIMEOUT,
        )
        cls._validar_http(resp)
        datos = resp.json()
        actual = datos.get("current")
        if not isinstance(actual, dict):
            raise ValueError("Formato inesperado de Open-Meteo.")

        temp = actual.get("temperature_2m")
        humedad = actual.get("relative_humidity_2m")
        codigo = actual.get("weather_code")
        if not cls._es_numero_finito(temp) or not (-90 <= temp <= 60):
            raise ValueError("Temperatura fuera de rango.")
        if not cls._es_numero_finito(humedad) or not (0 <= humedad <= 100):
            raise ValueError("Humedad fuera de rango.")

        return {
            "ok": True,
            "ciudad": ciudad.strip(),
            "temperatura_c": temp,
            "humedad": humedad,
            "estado": cls.ESTADOS_WMO.get(codigo, "Sin detalle"),
            "fuente": "Open-Meteo",
        }

    @classmethod
    def _clima_wttr(cls, ciudad: str) -> dict:
        ciudad_url = quote(ciudad.strip())
        resp = requests.get(f"https://wttr.in/{ciudad_url}?format=j1", timeout=cls.TIMEOUT)
        cls._validar_http(resp)
        datos = resp.json()
        actual = datos["current_condition"][0]
        temp = float(actual["temp_C"])
        humedad = float(actual["humidity"])
        if not cls._es_numero_finito(temp) or not (-90 <= temp <= 60):
            raise ValueError("Temperatura de respaldo fuera de rango.")
        if not cls._es_numero_finito(humedad) or not (0 <= humedad <= 100):
            raise ValueError("Humedad de respaldo fuera de rango.")

        return {
            "ok": True,
            "ciudad": ciudad.strip(),
            "temperatura_c": temp,
            "humedad": humedad,
            "estado": str(actual["weatherDesc"][0]["value"]),
            "fuente": "wttr.in (respaldo)",
        }

    @classmethod
    def consultar_clima(cls, ciudad: str, latitud: float | None = None, longitud: float | None = None) -> dict:
        if not isinstance(ciudad, str) or not ciudad.strip():
            raise ValueError("Debe ingresar una ciudad válida.")
        ciudad_limpia = ciudad.strip()
        if any(ord(c) < 32 or ord(c) == 127 for c in ciudad_limpia):
            raise ValueError("El nombre de la ciudad contiene caracteres no permitidos.")
        if len(ciudad_limpia) > cls.MAX_CIUDAD:
            raise ValueError(f"El nombre de la ciudad no puede superar los {cls.MAX_CIUDAD} caracteres.")

        coords = None
        if (latitud is None) != (longitud is None):
            raise ValueError("Debe indicar tanto latitud como longitud, o dejar ambas vacías.")
        if latitud is not None and longitud is not None:
            if not cls._es_numero_finito(latitud) or not (-90 <= latitud <= 90):
                raise ValueError("La latitud debe ser un número entre -90 y 90.")
            if not cls._es_numero_finito(longitud) or not (-180 <= longitud <= 180):
                raise ValueError("La longitud debe ser un número entre -180 y 180.")
            coords = (float(latitud), float(longitud))
        else:
            coords = cls.CIUDADES_CHILE.get(cls._normalizar_ciudad(ciudad_limpia))

        errores = []
        if coords is not None:
            try:
                return cls._clima_open_meteo(ciudad_limpia, coords[0], coords[1])
            except (requests.RequestException, ValueError, KeyError, TypeError, IndexError) as exc:
                errores.append(f"Open-Meteo: {exc}")

        try:
            return cls._clima_wttr(ciudad_limpia)
        except (requests.RequestException, ValueError, KeyError, TypeError, IndexError) as exc:
            errores.append(f"wttr.in: {exc}")

        return {
            "ok": False,
            "mensaje": "No fue posible consultar el clima en este momento (verifique su conexión).",
            "detalle": " | ".join(errores),
        }

    # --- INDICADORES ECONÓMICOS: Boostr (primaria) + mindicador.cl (respaldo) ---

    @classmethod
    def _indicadores_boostr(cls) -> dict:
        resp = requests.get(cls.URL_BOOSTR, timeout=cls.TIMEOUT)
        cls._validar_http(resp)
        datos = resp.json()
        if not isinstance(datos, dict) or datos.get("status") != "success":
            raise ValueError("Boostr no respondió con éxito.")

        data = datos.get("data", {})
        resultado = {}
        for clave, nombre in (("uf", "UF"), ("dolar", "DOLAR"), ("euro", "EURO")):
            bloque = data.get(clave)
            if not isinstance(bloque, dict):
                raise ValueError(f"Falta indicador {nombre} en Boostr.")
            valor = bloque.get("value")
            if not cls._es_numero_finito(valor) or valor <= 0:
                raise ValueError(f"Valor inválido para {nombre}.")
            resultado[nombre] = {
                "valor": round(float(valor), 2),
                "fecha": str(bloque.get("date", ""))[:10],
            }

        return {"ok": True, "fuente": "Boostr API", "indicadores": resultado}

    @classmethod
    def _indicadores_mindicador(cls) -> dict:
        resultado = {}
        for clave, nombre in (("uf", "UF"), ("dolar", "DOLAR"), ("euro", "EURO")):
            resp = requests.get(f"{cls.URL_MINDICADOR}/{clave}", timeout=cls.TIMEOUT)
            cls._validar_http(resp)
            datos = resp.json()
            ultimo = datos["serie"][0]
            valor = ultimo["valor"]
            if not cls._es_numero_finito(valor) or valor <= 0:
                raise ValueError(f"Valor inválido para {nombre}.")
            resultado[nombre] = {
                "valor": round(float(valor), 2),
                "fecha": str(ultimo["fecha"])[:10],
            }

        return {"ok": True, "fuente": "mindicador.cl (respaldo)", "indicadores": resultado}

    @classmethod
    def consultar_indicadores(cls) -> dict:
        errores = []
        for fn, nombre in (
            (cls._indicadores_boostr, "Boostr"),
            (cls._indicadores_mindicador, "mindicador.cl"),
        ):
            try:
                return fn()
            except (requests.RequestException, ValueError, KeyError, TypeError, IndexError) as exc:
                errores.append(f"{nombre}: {exc}")

        return {
            "ok": False,
            "mensaje": "No fue posible consultar los indicadores económicos en este momento.",
            "detalle": " | ".join(errores),
        }

    @classmethod
    def consultar_dolar_clp(cls) -> dict:
        res = cls.consultar_indicadores()
        if not res["ok"]:
            return res
        dolar = res["indicadores"]["DOLAR"]
        return {
            "ok": True,
            "moneda": "USD a CLP",
            "valor": dolar["valor"],
            "fecha": dolar["fecha"],
            "fuente": res["fuente"],
        }