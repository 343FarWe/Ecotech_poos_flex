# src/dominio/proyecto.py
from datetime import date


class Proyecto:
    ESTADOS_VALIDOS = ("activo", "cerrado")
    MIN_NOMBRE = 2
    MAX_NOMBRE = 120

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
        self.descripcion = descripcion.strip() if isinstance(descripcion, str) else ""
        self.fecha_inicio = fecha_inicio or date.today()
        self.ubicacion = ubicacion
        self.pais = pais
        self.estado = estado
        self.fecha_cierre = fecha_cierre

    @staticmethod
    def validar_nombre(nombre):
        if not isinstance(nombre, str):
            raise ValueError("El nombre del proyecto debe ser texto.")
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
            raise ValueError("El proyecto está cerrado y no admite cambios en registros de horas.")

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

        self._estado = "cerrado"
        self.fecha_cierre = fecha_cierre or date.today()

    def calcular_resumen_horas(self, registros_proyecto):
        """
        Retorna el resumen de horas aprobadas por empleado y el total del proyecto.
        Excluye registros pendientes y rechazados. Si no hay aprobadas, total = 0.
        """
        por_empleado = {}
        total = 0.0

        for registro in registros_proyecto:
            if registro.estado == "aprobado":
                clave = registro.empleado_nombre if getattr(registro, "empleado_nombre", None) else f"Empleado #{registro.empleado_id}"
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
        return f"{self.nombre} ({self.estado})"

    def __repr__(self):
        return f"Proyecto(id={self.id!r}, nombre={self.nombre!r}, estado={self.estado!r})"