# src/dominio/usuario.py
import hashlib
import hmac
import secrets


class Usuario:
    MIN_USERNAME = 3
    MAX_USERNAME = 50
    MIN_PASSWORD = 6
    MAX_PASSWORD = 128
    ROLES_VALIDOS = ("admin", "empleado")
    ITERACIONES_HASH = 100_000

    def __init__(
        self,
        username,
        password_hash,
        rol="empleado",
        empleado_id=None,
        activo=True,
        id=None,
    ):
        self.id = id
        self.username = username
        self.password_hash = password_hash
        self.rol = rol
        self.empleado_id = empleado_id
        self.activo = bool(activo)

    # --- Validaciones y propiedades ---

    @staticmethod
    def _sin_caracteres_control(texto: str, campo: str) -> None:
        if any(ord(c) < 32 or ord(c) == 127 for c in texto):
            raise ValueError(f"El {campo} no puede contener caracteres de control.")

    @staticmethod
    def validar_username(username):
        if not isinstance(username, str):
            raise ValueError("El nombre de usuario debe ser texto.")
        username = username.strip().lower()
        Usuario._sin_caracteres_control(username, "nombre de usuario")
        if not (Usuario.MIN_USERNAME <= len(username) <= Usuario.MAX_USERNAME):
            raise ValueError(
                f"El usuario debe tener entre {Usuario.MIN_USERNAME} y {Usuario.MAX_USERNAME} caracteres."
            )
        if any(c.isspace() for c in username):
            raise ValueError("El nombre de usuario no puede contener espacios.")
        return username

    @staticmethod
    def validar_password_plano(password_plano):
        if not isinstance(password_plano, str):
            raise ValueError("La contraseña debe ser texto.")
        if len(password_plano) < Usuario.MIN_PASSWORD:
            raise ValueError(
                f"La contraseña debe tener al menos {Usuario.MIN_PASSWORD} caracteres."
            )
        if len(password_plano) > Usuario.MAX_PASSWORD:
            raise ValueError(
                f"La contraseña no puede superar los {Usuario.MAX_PASSWORD} caracteres."
            )
        return password_plano

    @property
    def username(self):
        return self._username

    @username.setter
    def username(self, valor):
        self._username = self.validar_username(valor)

    @property
    def password_hash(self):
        return self._password_hash

    @password_hash.setter
    def password_hash(self, valor):
        if not isinstance(valor, str) or not valor.strip():
            raise ValueError("El hash de la contraseña no puede estar vacío.")
        self._password_hash = valor.strip()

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

    # --- Métodos de seguridad (Hashing PBKDF2-SHA256) ---

    @classmethod
    def generar_hash_password(cls, password_plano):
        """Genera un hash seguro con salt aleatorio en formato 'salt$hash_hex'."""
        cls.validar_password_plano(password_plano)
        salt = secrets.token_hex(16)
        derivado = hashlib.pbkdf2_hmac(
            "sha256",
            password_plano.encode("utf-8"),
            salt.encode("utf-8"),
            cls.ITERACIONES_HASH,
        )
        return f"{salt}${derivado.hex()}"

    @classmethod
    def crear_con_password(cls, username, password_plano, rol="empleado", empleado_id=None, id=None):
        """Método fábrica para crear un usuario encriptando automáticamente su contraseña."""
        password_hash = cls.generar_hash_password(password_plano)
        return cls(
            username=username,
            password_hash=password_hash,
            rol=rol,
            empleado_id=empleado_id,
            activo=True,
            id=id,
        )

    def verificar_password(self, password_plano):
        """Verifica la contraseña ingresada contra el hash almacenado en tiempo constante."""
        if (
            not self.activo
            or not isinstance(password_plano, str)
            or not password_plano
            or len(password_plano) > self.MAX_PASSWORD
        ):
            return False
        if "$" not in self._password_hash:
            return False

        salt, hash_guardado = self._password_hash.split("$", 1)
        if not salt or not hash_guardado:
            return False

        try:
            derivado = hashlib.pbkdf2_hmac(
                "sha256",
                password_plano.encode("utf-8"),
                salt.encode("utf-8"),
                self.ITERACIONES_HASH,
            )
            return hmac.compare_digest(derivado.hex(), hash_guardado)
        except (ValueError, TypeError):
            return False

    # --- Autorización ---

    def es_admin(self):
        return self._rol == "admin"

    def es_empleado(self):
        return self._rol == "empleado"

    def puede_acceder_empleado(self, empleado_id_objetivo):
        """El admin accede a cualquier empleado; el empleado solo a su propio registro."""
        if self.es_admin():
            return True
        return self.empleado_id == empleado_id_objetivo

    def __str__(self):
        estado = "activo" if self.activo else "inactivo"
        return f"[{self.id}] {self.username} ({self.rol} - {estado})"

    def __repr__(self):
        return (
            f"Usuario(id={self.id!r}, username={self.username!r}, "
            f"rol={self.rol!r}, empleado_id={self.empleado_id!r}, activo={self.activo!r})"
        )