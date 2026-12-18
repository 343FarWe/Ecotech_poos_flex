# src/servicios/auth_service.py
from datetime import date, datetime
import re
from dominio.empleado import Empleado
from dominio.usuario import Usuario
from persistencia.departamento_dao import DepartamentoDAO
from persistencia.empleado_dao import EmpleadoDAO
from persistencia.usuario_dao import UsuarioDAO


class AuthService:
    PATRON_FECHA = re.compile(r"^\d{4}-\d{2}-\d{2}$")

    def __init__(self):
        self.usuario_dao = UsuarioDAO()
        self.empleado_dao = EmpleadoDAO()
        self.depto_dao = DepartamentoDAO()

    @staticmethod
    def _validar_texto_opcional(valor: str | None, max_len: int, campo: str) -> str | None:
        if valor is None:
            return None
        if not isinstance(valor, str):
            raise ValueError(f"El campo '{campo}' debe ser texto.")
        limpio = valor.strip()
        if not limpio:
            return None
        if any(ord(c) < 32 or ord(c) == 127 for c in limpio):
            raise ValueError(f"El campo '{campo}' contiene caracteres no permitidos.")
        if len(limpio) > max_len:
            raise ValueError(f"El campo '{campo}' no puede superar los {max_len} caracteres.")
        return limpio

    @classmethod
    def _parsear_fecha_opcional(cls, fecha_str: str | date | None) -> date | None:
        if fecha_str is None:
            return None
        if isinstance(fecha_str, bool):
            raise ValueError("La fecha de contrato debe ser texto en formato AAAA-MM-DD.")
        if isinstance(fecha_str, datetime):
            return fecha_str.date()
        if isinstance(fecha_str, date):
            return fecha_str
        if not isinstance(fecha_str, str):
            raise ValueError("La fecha de contrato debe ser texto en formato AAAA-MM-DD.")
        limpio = fecha_str.strip()
        if not limpio:
            return None
        if not cls.PATRON_FECHA.fullmatch(limpio):
            raise ValueError("La fecha de contrato debe tener formato AAAA-MM-DD.")
        try:
            return date.fromisoformat(limpio)
        except ValueError as exc:
            raise ValueError("La fecha de contrato debe tener formato AAAA-MM-DD válido.") from exc

    def iniciar_sesion(self, username: str, password: str) -> Usuario:
        if not isinstance(username, str) or not username.strip():
            raise ValueError("El nombre de usuario no puede estar vacío.")
        if not isinstance(password, str) or not password:
            raise ValueError("La contraseña no puede estar vacía.")

        # Evita enumeración y consumo excesivo de CPU con entradas desproporcionadas
        username_limpio = username.strip().lower()
        if len(username_limpio) > Usuario.MAX_USERNAME or len(password) > Usuario.MAX_PASSWORD:
            raise PermissionError("Credenciales inválidas o usuario inactivo.")
        if any(ord(c) < 32 or ord(c) == 127 for c in username_limpio):
            raise PermissionError("Credenciales inválidas o usuario inactivo.")

        try:
            usuario = self.usuario_dao.obtener_por_username(username_limpio)
        except RuntimeError as exc:
            raise RuntimeError("No fue posible validar las credenciales en la base de datos.") from exc

        if usuario is None or not usuario.verificar_password(password):
            raise PermissionError("Credenciales inválidas o usuario inactivo.")

        return usuario

    def registrar_usuario_publico(
        self,
        nombre: str,
        correo: str,
        username: str,
        password_plano: str,
        password_confirmacion: str | None = None,
        direccion: str | None = None,
        telefono: str | None = None,
        fecha_contrato_str: str | None = None,
        competencia: str | None = None,
        departamento_id: int | None = None,
    ) -> int:
        """
        Registra un empleado y su cuenta de acceso desde el menú público.
        Por seguridad, el rol se fija SIEMPRE en 'empleado' (no admite escalamiento).
        """
        username_limpio = Usuario.validar_username(username)
        Usuario.validar_password_plano(password_plano)
        if password_confirmacion is not None and password_plano != password_confirmacion:
            raise ValueError("Las contraseñas no coinciden.")

        if self.usuario_dao.obtener_por_username(username_limpio) is not None:
            raise ValueError(f"El nombre de usuario '{username_limpio}' ya está en uso.")

        depto = None
        if departamento_id is not None:
            if isinstance(departamento_id, bool) or not isinstance(departamento_id, int) or departamento_id < 1:
                raise ValueError("El ID de departamento debe ser un número entero positivo.")
            depto = self.depto_dao.obtener_por_id(departamento_id)
            if depto is None:
                raise ValueError(f"No existe el departamento con ID {departamento_id}.")

        direccion_ok = self._validar_texto_opcional(direccion, Empleado.MAX_DIRECCION, "dirección")
        telefono_ok = self._validar_texto_opcional(telefono, Empleado.MAX_TELEFONO, "teléfono")
        competencia_ok = self._validar_texto_opcional(competencia, Empleado.MAX_COMPETENCIA, "competencia")
        fecha_contrato = self._parsear_fecha_opcional(fecha_contrato_str)

        nuevo_emp = Empleado(
            nombre=nombre,
            correo=correo,
            direccion=direccion_ok,
            telefono=telefono_ok,
            fecha_contrato=fecha_contrato,
            salario=0.0,
            competencia=competencia_ok,
            departamento=depto,
            rol="empleado",
        )
        emp_id = self.empleado_dao.crear(nuevo_emp)

        try:
            nuevo_usr = Usuario.crear_con_password(
                username=username_limpio,
                password_plano=password_plano,
                rol="empleado",
                empleado_id=emp_id,
            )
            self.usuario_dao.crear(nuevo_usr)
        except Exception:
            # Reversión manual para no dejar empleados huérfanos sin cuenta
            try:
                self.empleado_dao.eliminar(emp_id)
            except Exception:
                pass
            raise

        return emp_id