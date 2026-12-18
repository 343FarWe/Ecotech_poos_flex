# src/dominio/registro_tiempo.py
from datetime import date, datetime
import math
import re


class RegistroTiempo:
    ESTADOS_VALIDOS = ("pendiente", "aprobado", "rechazado")
    MAX_DESCRIPCION = 255
    MAX_MOTIVO = 255
    PATRON_FECHA = re.compile(r"^\d{4}-\d{2}-\d{2}$")

    def __init__(
        self,
        proyecto,
        fecha,
        horas,
        descripcion="",
        empleado_id=None,
        empleado_nombre=None,
        id_registro=None,
        estado="pendiente",
        motivo_rechazo=None,
        revisado_por=None,
        fecha_revision=None,
    ):
        self.id_registro = id_registro
        self.proyecto = proyecto
        self.empleado_id = empleado_id
        self.empleado_nombre = empleado_nombre
        self.fecha = fecha
        self.horas = horas
        self.descripcion = descripcion

        if not isinstance(estado, str):
            raise ValueError(f"Estado inválido. Permitidos: {', '.join(self.ESTADOS_VALIDOS)}.")
        estado_norm = estado.strip().lower()
        if estado_norm not in self.ESTADOS_VALIDOS:
            raise ValueError(f"Estado inválido. Permitidos: {', '.join(self.ESTADOS_VALIDOS)}.")
        self._estado = estado_norm
        self.motivo_rechazo = motivo_rechazo.strip() if isinstance(motivo_rechazo, str) else motivo_rechazo
        self.revisado_por = revisado_por
        self.fecha_revision = fecha_revision

    @staticmethod
    def _parsear_fecha(valor):
        if isinstance(valor, bool):
            raise ValueError("La fecha debe ser un objeto datetime.date o texto AAAA-MM-DD.")
        if isinstance(valor, datetime):
            return valor.date()
        if isinstance(valor, date):
            return valor
        if isinstance(valor, str):
            texto = valor.strip()
            if not RegistroTiempo.PATRON_FECHA.fullmatch(texto):
                raise ValueError("La fecha debe tener formato AAAA-MM-DD.")
            try:
                return date.fromisoformat(texto)
            except ValueError as exc:
                raise ValueError("La fecha no corresponde a una fecha válida (AAAA-MM-DD).") from exc
        raise ValueError("La fecha debe ser un objeto datetime.date o texto AAAA-MM-DD.")

    @property
    def fecha(self):
        return self._fecha

    @fecha.setter
    def fecha(self, valor):
        fecha_ok = self._parsear_fecha(valor)

        if self.proyecto is not None:
            fecha_inicio = getattr(self.proyecto, "fecha_inicio", None)
            if isinstance(fecha_inicio, str):
                fecha_inicio = date.fromisoformat(fecha_inicio)
            if isinstance(fecha_inicio, date) and fecha_ok < fecha_inicio:
                raise ValueError(
                    f"La fecha del registro ({fecha_ok}) no puede ser anterior al inicio del proyecto ({fecha_inicio})."
                )

            fecha_cierre = getattr(self.proyecto, "fecha_cierre", None)
            if isinstance(fecha_cierre, str):
                fecha_cierre = date.fromisoformat(fecha_cierre)
            if isinstance(fecha_cierre, date) and fecha_ok > fecha_cierre:
                raise ValueError(
                    f"La fecha del registro ({fecha_ok}) no puede ser posterior al cierre del proyecto ({fecha_cierre})."
                )

        self._fecha = fecha_ok

    @property
    def horas(self):
        return self._horas

    @horas.setter
    def horas(self, valor):
        if (
            isinstance(valor, bool)
            or not isinstance(valor, (int, float))
            or not math.isfinite(valor)
            or valor <= 0
            or valor > 24
        ):
            raise ValueError("Las horas deben ser un número finito mayor a 0 y no superar 24.")
        self._horas = float(valor)

    @property
    def descripcion(self):
        return self._descripcion

    @descripcion.setter
    def descripcion(self, valor):
        if valor is None:
            self._descripcion = ""
            return
        if not isinstance(valor, str):
            raise ValueError("La descripción debe ser texto.")
        if "\x00" in valor:
            raise ValueError("La descripción contiene caracteres no permitidos.")
        limpio = valor.strip()
        if len(limpio) > self.MAX_DESCRIPCION:
            raise ValueError(f"La descripción no puede superar {self.MAX_DESCRIPCION} caracteres.")
        self._descripcion = limpio

    @property
    def estado(self):
        return self._estado

    # --- Reglas de negocio de revisión y corrección (Unidad 4) ---

    def _validar_proyecto_activo(self):
        if hasattr(self.proyecto, "esta_cerrado") and self.proyecto.esta_cerrado:
            raise ValueError("El proyecto está cerrado. No se permiten cambios ni revisiones.")

    def aprobar(self, administrador_nombre, fecha_revision=None):
        """Solo un administrador puede aprobar un registro pendiente de un proyecto activo."""
        self._validar_proyecto_activo()
        if self._estado != "pendiente":
            raise ValueError("Solo se pueden aprobar registros en estado 'pendiente'.")

        self._estado = "aprobado"
        self.motivo_rechazo = None
        self.revisado_por = administrador_nombre
        self.fecha_revision = fecha_revision or date.today()

    def rechazar(self, motivo, administrador_nombre, fecha_revision=None):
        """Solo un administrador puede rechazar un registro pendiente, indicando un motivo obligatorio."""
        self._validar_proyecto_activo()
        if self._estado != "pendiente":
            raise ValueError("Solo se pueden rechazar registros en estado 'pendiente'.")
        if not isinstance(motivo, str) or not motivo.strip():
            raise ValueError("Debe indicar un motivo para rechazar el registro de horas.")
        if "\x00" in motivo:
            raise ValueError("El motivo contiene caracteres no permitidos.")
        motivo_limpio = motivo.strip()
        if len(motivo_limpio) > self.MAX_MOTIVO:
            raise ValueError(f"El motivo de rechazo no puede superar {self.MAX_MOTIVO} caracteres.")

        self._estado = "rechazado"
        self.motivo_rechazo = motivo_limpio
        self.revisado_por = administrador_nombre
        self.fecha_revision = fecha_revision or date.today()

    def corregir_y_reenviar(self, horas=None, fecha=None, descripcion=None):
        """
        El empleado solo puede corregir registros rechazados mientras el proyecto siga activo.
        Al reenviarlo, vuelve a estado 'pendiente' y requiere nueva revisión.
        """
        self._validar_proyecto_activo()
        if self._estado == "aprobado":
            raise ValueError("No se puede modificar un registro de horas que ya fue aprobado.")
        if self._estado != "rechazado":
            raise ValueError("Solo se pueden corregir y reenviar registros en estado 'rechazado'.")

        if horas is not None:
            self.horas = horas
        if fecha is not None:
            self.fecha = fecha
        if descripcion is not None:
            self.descripcion = descripcion

        self._estado = "pendiente"
        self.motivo_rechazo = None
        self.revisado_por = None
        self.fecha_revision = None

    def __str__(self):
        base = f"[{self.estado.upper()}] {self.fecha} - {self.horas}h ({self.descripcion})"
        if self._estado == "rechazado" and self.motivo_rechazo:
            base += f" | Motivo: {self.motivo_rechazo}"
        return base

    def __repr__(self):
        return (
            f"RegistroTiempo(id={self.id_registro!r}, fecha={self.fecha!r}, "
            f"horas={self.horas!r}, estado={self.estado!r})"
        )