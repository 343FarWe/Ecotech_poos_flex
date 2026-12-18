# src/dominio/departamento.py


class Departamento:
    MIN_NOMBRE = 2
    MAX_NOMBRE = 80
    MIN_CODIGO = 2
    MAX_CODIGO = 20

    def __init__(self, nombre, codigo, gerente_id=None, id=None):
        self.id = id
        self.nombre = nombre
        self.codigo = codigo
        self.gerente_id = gerente_id

    @staticmethod
    def validar_nombre(nombre):
        if not isinstance(nombre, str):
            raise ValueError("El nombre del departamento debe ser texto.")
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
        return codigo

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

    def __str__(self):
        gerente_txt = f" | Gerente ID: {self.gerente_id}" if self.gerente_id else ""
        return f"[{self.codigo}] {self.nombre}{gerente_txt}"

    def __repr__(self):
        return (
            f"Departamento(id={self.id!r}, nombre={self.nombre!r}, "
            f"codigo={self.codigo!r}, gerente_id={self.gerente_id!r})"
        )