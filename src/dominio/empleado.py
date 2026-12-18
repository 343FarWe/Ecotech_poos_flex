# src/dominio/empleado.py
from datetime import date, datetime
import math
import re
from dominio.departamento import Departamento
from dominio.registro_tiempo import RegistroTiempo


class Empleado:
    MIN_NOMBRE = 2
    MAX_NOMBRE = 80
    MIN_CORREO = 5
    MAX_CORREO = 150
    MAX_DIRECCION = 150
    MAX_TELEFONO = 30
    MAX_COMPETENCIA = 120
    MAX_SALARIO = 9_999_999_999.99
    ROLES_VALIDOS = ("admin", "empleado")
    PATRON_CORREO = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    PATRON_TELEFONO = re.compile(r"^[0-9+\-\s()]+$")
    PATRON_FECHA = re.compile(r"^\d{4}-\d{2}-\d{2}$")

    def __init__(
        self,
        nombre,
        correo,
        direccion=None,
        telefono=None,
        fecha_contrato=None,
        salario=0.0,
        competencia=None,
        departamento=None,
        rol="empleado",
        id=None,
    ):
        self.id = id
        self.nombre = nombre
        self.correo = correo
        self.direccion = direccion
        self.telefono = telefono
        self.fecha_contrato = fecha_contrato
        self.salario = salario
        self.competencia = competencia
        self.departamento = departamento
        self.rol = rol
        self._proyectos = []
        self._registros_tiempo = []
        self._contador_registros = 1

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
            raise ValueError("El nombre debe ser texto.")
        if any(ord(c) < 32 or ord(c) == 127 for c in nombre):
            raise ValueError("El nombre contiene caracteres no permitidos.")
        nombre = nombre.strip()
        if not (Empleado.MIN_NOMBRE <= len(nombre) <= Empleado.MAX_NOMBRE):
            raise ValueError(
                f"El nombre debe tener entre {Empleado.MIN_NOMBRE} y {Empleado.MAX_NOMBRE} caracteres."
            )
        return nombre

    @staticmethod
    def validar_correo(correo):
        if not isinstance(correo, str):
            raise ValueError("El correo debe ser texto.")
        if any(ord(c) < 32 or ord(c) == 127 for c in correo):
            raise ValueError("El correo contiene caracteres no permitidos.")
        correo = correo.strip().lower()
        if not (Empleado.MIN_CORREO <= len(correo) <= Empleado.MAX_CORREO):
            raise ValueError(
                f"El correo debe tener entre {Empleado.MIN_CORREO} y {Empleado.MAX_CORREO} caracteres."
            )
        if not Empleado.PATRON_CORREO.fullmatch(correo):
            raise ValueError("El formato del correo electrónico no es válido.")
        return correo

    @property
    def nombre(self):
        return self._nombre

    @nombre.setter
    def nombre(self, valor):
        self._nombre = self.validar_nombre(valor)

    @property
    def correo(self):
        return self._correo

    @correo.setter
    def correo(self, valor):
        self._correo = self.validar_correo(valor)

    @property
    def direccion(self):
        return self._direccion

    @direccion.setter
    def direccion(self, valor):
        self._direccion = self._limpiar_opcional(valor, "dirección", self.MAX_DIRECCION)

    @property
    def telefono(self):
        return self._telefono

    @telefono.setter
    def telefono(self, valor):
        limpio = self._limpiar_opcional(valor, "teléfono", self.MAX_TELEFONO)
        if limpio is not None and not self.PATRON_TELEFONO.fullmatch(limpio):
            raise ValueError("El teléfono solo puede contener dígitos, espacios y los símbolos +, -, (, ).")
        self._telefono = limpio

    @property
    def competencia(self):
        return self._competencia

    @competencia.setter
    def competencia(self, valor):
        self._competencia = self._limpiar_opcional(valor, "competencia", self.MAX_COMPETENCIA)

    @property
    def fecha_contrato(self):
        return self._fecha_contrato

    @fecha_contrato.setter
    def fecha_contrato(self, valor):
        if valor is None:
            self._fecha_contrato = None
            return
        if isinstance(valor, bool):
            raise ValueError("La fecha de contrato debe ser date o texto AAAA-MM-DD.")
        if isinstance(valor, datetime):
            self._fecha_contrato = valor.date()
            return
        if isinstance(valor, date):
            self._fecha_contrato = valor
            return
        if isinstance(valor, str):
            texto = valor.strip()
            if not texto:
                self._fecha_contrato = None
                return
            if not self.PATRON_FECHA.fullmatch(texto):
                raise ValueError("La fecha de contrato debe tener formato AAAA-MM-DD.")
            try:
                self._fecha_contrato = date.fromisoformat(texto)
                return
            except ValueError as exc:
                raise ValueError("La fecha de contrato no corresponde a una fecha válida (AAAA-MM-DD).") from exc
        raise ValueError("La fecha de contrato debe ser date o texto AAAA-MM-DD.")

    @property
    def salario(self):
        return self._salario

    @salario.setter
    def salario(self, valor):
        if valor is None:
            self._salario = 0.0
            return
        if (
            isinstance(valor, bool)
            or not isinstance(valor, (int, float))
            or not math.isfinite(valor)
            or valor < 0
            or valor > self.MAX_SALARIO
        ):
            raise ValueError(
                f"El salario debe ser un número finito entre 0 y {self.MAX_SALARIO:.2f}."
            )
        self._salario = float(valor)

    @property
    def departamento(self):
        return self._departamento

    @departamento.setter
    def departamento(self, valor):
        if valor is not None and not isinstance(valor, Departamento):
            raise ValueError("El departamento debe ser una instancia de Departamento o None.")
        self._departamento = valor

    @property
    def rol(self):
        return self._rol

    @rol.setter
    def rol(self, valor):
        if not isinstance(valor, str):
            raise ValueError("El rol debe ser texto.")
        rol_limpio = valor.strip().lower()
        if rol_limpio not in self.ROLES_VALIDOS:
            raise ValueError(f"Rol inválido. Permitidos: {', '.join(self.ROLES_VALIDOS)}.")
        self._rol = rol_limpio

    # --- Consultas propias ---

    def consultar_perfil(self):
        return {
            "id": self.id,
            "nombre": self.nombre,
            "correo": self.correo,
            "direccion": self.direccion,
            "telefono": self.telefono,
            "fecha_contrato": self.fecha_contrato,
            "salario": self.salario,
            "competencia": self.competencia,
            "departamento": str(self.departamento) if self.departamento else None,
            "rol": self.rol,
        }

    def consultar_departamento(self):
        return self.departamento

    def asignar_proyecto(self, proyecto):
        if proyecto not in self._proyectos:
            self._proyectos.append(proyecto)

    def consultar_proyectos_asignados(self):
        return list(self._proyectos)

    # --- Gestión de registros de tiempo propios (Reglas Unidad 4) ---

    def registrar_tiempo(self, proyecto, fecha, horas, descripcion=""):
        if proyecto not in self._proyectos:
            raise ValueError("El proyecto no está asignado a este empleado.")
        if hasattr(proyecto, "validar_abierto"):
            proyecto.validar_abierto()

        registro = RegistroTiempo(
            id_registro=self._contador_registros,
            proyecto=proyecto,
            empleado_id=self.id,
            empleado_nombre=self.nombre,
            fecha=fecha,
            horas=horas,
            descripcion=descripcion,
            estado="pendiente",
        )
        self._contador_registros += 1
        self._registros_tiempo.append(registro)
        return registro

    def editar_tiempo(self, id_registro, horas=None, fecha=None, descripcion=None):
        for registro in self._registros_tiempo:
            if registro.id_registro == id_registro:
                registro.corregir_y_reenviar(
                    horas=horas,
                    fecha=fecha,
                    descripcion=descripcion,
                )
                return registro
        raise ValueError(f"No se encontró el registro de tiempo {id_registro} del empleado.")

    def consultar_tiempos(self, proyecto=None, fecha=None, estado=None):
        resultados = self._registros_tiempo
        if proyecto is not None:
            resultados = [r for r in resultados if r.proyecto == proyecto]
        if fecha is not None:
            resultados = [r for r in resultados if r.fecha == fecha]
        if estado is not None:
            estado_limpio = estado.strip().lower()
            resultados = [r for r in resultados if r.estado == estado_limpio]
        return list(resultados)

    # --- Acciones restringidas por rol ---

    def modificar_datos_otro_empleado(self, otro_empleado, **cambios):
        if self.rol != "admin":
            raise PermissionError(
                "Un empleado no tiene permiso para modificar datos de otros empleados."
            )
        for campo, valor in cambios.items():
            if hasattr(otro_empleado, campo):
                setattr(otro_empleado, campo, valor)

    def eliminar_departamento(self, departamento):
        if self.rol != "admin":
            raise PermissionError(
                "Un empleado no tiene permiso para eliminar departamentos."
            )

    def cambiar_rol_usuario(self, usuario, nuevo_rol):
        if self.rol != "admin":
            raise PermissionError(
                "Un empleado no tiene permiso para cambiar roles de otros usuarios."
            )
        usuario.rol = nuevo_rol

    def __str__(self):
        depto = self.departamento.nombre if self.departamento else "Sin departamento"
        return f"[{self.id}] {self.nombre} ({self.rol}) - {depto}"

    def __repr__(self):
        return (
            f"Empleado(id={self.id!r}, nombre={self.nombre!r}, "
            f"correo={self.correo!r}, rol={self.rol!r})"
        )