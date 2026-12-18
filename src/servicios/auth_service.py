# src/servicios/auth_service.py
from dominio.usuario import Usuario
from persistencia.usuario_dao import UsuarioDAO


class AuthService:
    def __init__(self):
        self.usuario_dao = UsuarioDAO()

    def iniciar_sesion(self, username: str, password: str) -> Usuario:
        if not isinstance(username, str) or not username.strip():
            raise ValueError("El nombre de usuario no puede estar vacío.")
        if not isinstance(password, str) or not password:
            raise ValueError("La contraseña no puede estar vacía.")

        try:
            usuario = self.usuario_dao.obtener_por_username(username)
        except RuntimeError as exc:
            raise RuntimeError("No fue posible validar las credenciales en la base de datos.") from exc

        if usuario is None or not usuario.verificar_password(password):
            raise PermissionError("Credenciales inválidas o usuario inactivo.")

        return usuario