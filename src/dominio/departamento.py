# src/dominio/departamento.py
import re


class Departamento:
    MIN_NOMBRE = 2
    MAX_NOMBRE = 80
    MIN_CODIGO = 2
    MAX_CODIGO = 20
    PATRON_CODIGO = re.compile(r"^[A-Z0-9_-]+$")

    def __init__(self, nombre, codigo, gerente_id=None, id=None):
        self.id = id
        self.nombre = nombre
        self.codigo = codigo
        self.gerente_id = gerente_id

    @staticmethod
    def validar_nombre(nombre):
        if not isinstance(nombre, str):
            raise ValueError("El nombre del departamento debe ser texto.")
        if any(ord(c) < 32 or ord(c) == 127 for c in nombre):
            raise ValueError("El nombre del departamento contiene caracteres no permitidos.")
        nombre = nombre.strip()
        if not (Departamento.MIN_NOMBRE <= len(nombre) <= Departamento.MAX_NOMBRE):
            raise ValueError(
                f"El nombre del departamento debe tener entre {Departamento.MIN_NOMBRE} y {Departamento.MAX_NOMBRE} caracteres."
            )
        return nombre

    @staticmethod
    def validar_codigo(codigo):
        if not isinstance(codigo, str):
            raise ValueError("El código del departamento debe ser texto.")
        codigo = codigo.strip().upper()
        if not (Departamento.MIN_CODIGO <= len(codigo) <= Departamento.MAX_CODIGO):
            raise ValueError(
                f"El código debe tener entre {Departamento.MIN_CODIGO} y {Departamento.MAX_CODIGO} caracteres."
            )
        if not Departamento.PATRON_CODIGO.fullmatch(codigo):
            raise ValueError("El código solo puede contener letras, números, guiones y guion bajo.")
        return codigo

    @staticmethod
    def validar_gerente_id(gerente_id):
        if gerente_id is None:
            return None
        if isinstance(gerente_id, bool) or not isinstance(gerente_id, int) or gerente_id <= 0:
            raise ValueError("El gerente_id debe ser un número entero positivo o None.")
        return gerente_id

    @property
    def nombre(self):
        return self._nombre

    @nombre.setter
    def nombre(self, valor):
        self._nombre = self.validar_nombre(valor)

    @property
    def codigo(self):
        return self._codigo

    @codigo.setter
    def codigo(self, valor):
        self._codigo = self.validar_codigo(valor)

    @property
    def gerente_id(self):
        return self._gerente_id

    @gerente_id.setter
    def gerente_id(self, valor):
        self._gerente_id = self.validar_gerente_id(valor)

    def __str__(self):
        gerente_txt = f" | Gerente ID: {self.gerente_id}" if self.gerente_id else ""
        return f"[{self.codigo}] {self.nombre}{gerente_txt}"

    def __repr__(self):
        return (
            f"Departamento(id={self.id!r}, nombre={self.nombre!r}, "
            f"codigo={self.codigo!r}, gerente_id={self.gerente_id!r})"
        )