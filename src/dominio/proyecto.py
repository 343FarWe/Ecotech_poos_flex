# src/dominio/proyecto.py
from datetime import date, datetime
import re


class Proyecto:
    ESTADOS_VALIDOS = ("activo", "cerrado")
    MIN_NOMBRE = 2
    MAX_NOMBRE = 120
    MAX_DESCRIPCION = 1000
    MAX_UBICACION = 100
    MAX_PAIS = 80
    PATRON_FECHA = re.compile(r"^\d{4}-\d{2}-\d{2}$")

    def __init__(
        self,
        nombre,
        descripcion="",
        fecha_inicio=None,
        estado="activo",
        ubicacion=None,
        pais=None,
        fecha_cierre=None,
        id=None,
    ):
        self.id = id
        self.nombre = nombre
        self.descripcion = descripcion
        self._fecha_inicio = None
        self._fecha_cierre = None
        self.fecha_inicio = fecha_inicio if fecha_inicio is not None else date.today()
        self.ubicacion = ubicacion
        self.pais = pais
        self.estado = estado
        self.fecha_cierre = fecha_cierre

    @staticmethod
    def _parsear_fecha(valor, campo="fecha"):
        if isinstance(valor, bool):
            raise ValueError(f"La {campo} debe ser un objeto date o texto AAAA-MM-DD.")
        if isinstance(valor, datetime):
            return valor.date()
        if isinstance(valor, date):
            return valor
        if isinstance(valor, str):
            texto = valor.strip()
            if not Proyecto.PATRON_FECHA.fullmatch(texto):
                raise ValueError(f"La {campo} debe tener formato AAAA-MM-DD.")
            try:
                return date.fromisoformat(texto)
            except ValueError as exc:
                raise ValueError(
                    f"La {campo} no corresponde a una fecha válida (AAAA-MM-DD)."
                ) from exc
        raise ValueError(f"La {campo} debe ser un objeto date o texto AAAA-MM-DD.")

    @staticmethod
    def _limpiar_opcional(valor, campo: str, max_len: int):
        if valor is None:
            return None
        if not isinstance(valor, str):
            raise ValueError(f"El campo '{campo}' debe ser texto.")
        if any(ord(c) < 32 or ord(c) == 127 for c in valor):
            raise ValueError(f"El campo '{campo}' contiene caracteres no permitidos.")
        limpio = valor.strip()
        if not limpio:
            return None
        if len(limpio) > max_len:
            raise ValueError(f"El campo '{campo}' no puede superar {max_len} caracteres.")
        return limpio

    @staticmethod
    def validar_nombre(nombre):
        if not isinstance(nombre, str):
            raise ValueError("El nombre del proyecto debe ser texto.")
        if any(ord(c) < 32 or ord(c) == 127 for c in nombre):
            raise ValueError("El nombre del proyecto contiene caracteres no permitidos.")
        nombre = nombre.strip()
        if not (Proyecto.MIN_NOMBRE <= len(nombre) <= Proyecto.MAX_NOMBRE):
            raise ValueError(
                f"El nombre del proyecto debe tener entre {Proyecto.MIN_NOMBRE} y {Proyecto.MAX_NOMBRE} caracteres."
            )
        return nombre

    @property
    def nombre(self):
        return self._nombre

    @nombre.setter
    def nombre(self, valor):
        self._nombre = self.validar_nombre(valor)

    @property
    def descripcion(self):
        return self._descripcion

    @descripcion.setter
    def descripcion(self, valor):
        if valor is None:
            self._descripcion = ""
            return
        if not isinstance(valor, str):
            raise ValueError("La descripción del proyecto debe ser texto.")
        if "\x00" in valor:
            raise ValueError("La descripción contiene caracteres no permitidos.")
        limpio = valor.strip()
        if len(limpio) > self.MAX_DESCRIPCION:
            raise ValueError(f"La descripción no puede superar {self.MAX_DESCRIPCION} caracteres.")
        self._descripcion = limpio

    @property
    def ubicacion(self):
        return self._ubicacion

    @ubicacion.setter
    def ubicacion(self, valor):
        self._ubicacion = self._limpiar_opcional(valor, "ubicación", self.MAX_UBICACION)

    @property
    def pais(self):
        return self._pais

    @pais.setter
    def pais(self, valor):
        self._pais = self._limpiar_opcional(valor, "país", self.MAX_PAIS)

    @property
    def fecha_inicio(self):
        return self._fecha_inicio

    @fecha_inicio.setter
    def fecha_inicio(self, valor):
        fecha_ok = self._parsear_fecha(valor, "fecha de inicio")
        if self._fecha_cierre is not None and fecha_ok > self._fecha_cierre:
            raise ValueError("La fecha de inicio no puede ser posterior a la fecha de cierre.")
        self._fecha_inicio = fecha_ok

    @property
    def fecha_cierre(self):
        return self._fecha_cierre

    @fecha_cierre.setter
    def fecha_cierre(self, valor):
        if valor is None or (isinstance(valor, str) and not valor.strip()):
            self._fecha_cierre = None
            return
        fecha_ok = self._parsear_fecha(valor, "fecha de cierre")
        if self._fecha_inicio is not None and fecha_ok < self._fecha_inicio:
            raise ValueError("La fecha de cierre no puede ser anterior a la fecha de inicio del proyecto.")
        self._fecha_cierre = fecha_ok

    @property
    def estado(self):
        return self._estado

    @estado.setter
    def estado(self, valor):
        if not isinstance(valor, str):
            raise ValueError("El estado debe ser texto.")
        estado_limpio = valor.strip().lower()
        if estado_limpio not in self.ESTADOS_VALIDOS:
            raise ValueError(f"Estado inválido. Permitidos: {', '.join(self.ESTADOS_VALIDOS)}.")
        self._estado = estado_limpio

    @property
    def esta_activo(self):
        return self._estado == "activo"

    @property
    def esta_cerrado(self):
        return self._estado == "cerrado"

    # --- Reglas de negocio de cierre y resumen (Unidad 4) ---

    def puede_recibir_cambios(self):
        """Un proyecto cerrado bloquea altas, ediciones, correcciones y revisiones."""
        return self.esta_activo

    def validar_abierto(self):
        if self.esta_cerrado:
            raise ValueError("El proyecto está cerrado y no admite cambios ni modificaciones.")

    def cerrar(self, registros_proyecto, usuario_rol, fecha_cierre=None):
        """Solo el admin puede cerrar un proyecto, y solo si no hay registros pendientes."""
        if usuario_rol != "admin":
            raise PermissionError("Solo el administrador puede cerrar un proyecto.")
        if self.esta_cerrado:
            raise ValueError("El proyecto ya se encuentra cerrado.")

        hay_pendientes = any(r.estado == "pendiente" for r in registros_proyecto)
        if hay_pendientes:
            raise ValueError(
                "No se puede cerrar el proyecto porque existen registros de horas pendientes de revisión."
            )

        self.fecha_cierre = fecha_cierre if fecha_cierre is not None else date.today()
        self._estado = "cerrado"

    def calcular_resumen_horas(self, registros_proyecto):
        """
        Retorna el resumen de horas aprobadas por empleado y el total del proyecto.
        Excluye registros pendientes y rechazados. Si no hay aprobadas, total = 0.
        """
        por_empleado = {}
        total = 0.0

        for registro in registros_proyecto:
            if registro.estado == "aprobado":
                clave = (
                    registro.empleado_nombre
                    if getattr(registro, "empleado_nombre", None)
                    else f"Empleado #{registro.empleado_id}"
                )
                por_empleado[clave] = por_empleado.get(clave, 0.0) + float(registro.horas)
                total += float(registro.horas)

        return {
            "proyecto_id": self.id,
            "proyecto_nombre": self.nombre,
            "estado": self.estado,
            "horas_por_empleado": por_empleado,
            "total_aprobado": total,
        }

    def __str__(self):
        return f"[{self.id}] {self.nombre} ({self.estado}) - Inicio: {self.fecha_inicio}"

    def __repr__(self):
        return f"Proyecto(id={self.id!r}, nombre={self.nombre!r}, estado={self.estado!r})"