# src/servicios/ecotech_service.py
from datetime import date
from dominio.departamento import Departamento
from dominio.empleado import Empleado
from dominio.proyecto import Proyecto
from dominio.registro_tiempo import RegistroTiempo
from dominio.usuario import Usuario
from persistencia.departamento_dao import DepartamentoDAO
from persistencia.empleado_dao import EmpleadoDAO
from persistencia.proyecto_dao import ProyectoDAO
from persistencia.registro_tiempo_dao import RegistroTiempoDAO
from persistencia.usuario_dao import UsuarioDAO


class EcoTechService:
    def __init__(self):
        self.depto_dao = DepartamentoDAO()
        self.emp_dao = EmpleadoDAO()
        self.proy_dao = ProyectoDAO()
        self.reg_dao = RegistroTiempoDAO()
        self.usr_dao = UsuarioDAO()

    def _exigir_admin(self, usuario: Usuario):
        if not usuario.es_admin():
            raise PermissionError("Acceso denegado: esta operación requiere rol de administrador.")

    # --- CRUD EMPLEADOS (Admin) y Perfil propio (Empleado) ---

    def crear_empleado_con_usuario(
        self,
        usuario_actual: Usuario,
        nombre: str,
        correo: str,
        username: str,
        password_plano: str,
        salario: float = 0.0,
        departamento_id: int | None = None,
        rol: str = "empleado",
    ) -> int:
        self._exigir_admin(usuario_actual)
        depto = self.depto_dao.obtener_por_id(departamento_id) if departamento_id else None
        nuevo_emp = Empleado(nombre=nombre, correo=correo, salario=salario, departamento=depto, rol=rol)
        emp_id = self.emp_dao.crear(nuevo_emp)

        nuevo_usr = Usuario.crear_con_password(
            username=username,
            password_plano=password_plano,
            rol=rol,
            empleado_id=emp_id,
        )
        self.usr_dao.crear(nuevo_usr)
        return emp_id

    def listar_empleados(self, usuario_actual: Usuario) -> list[Empleado]:
        self._exigir_admin(usuario_actual)
        return self.emp_dao.listar_todos()

    def consultar_mi_perfil(self, usuario_actual: Usuario) -> dict:
        if usuario_actual.empleado_id is None:
            return {"username": usuario_actual.username, "rol": usuario_actual.rol}
        emp = self.emp_dao.obtener_por_id(usuario_actual.empleado_id)
        if not emp:
            raise ValueError("No se encontró la ficha de empleado asociada.")
        return emp.consultar_perfil()

    # --- DEPARTAMENTOS Y PROYECTOS (Admin) ---

    def crear_departamento(self, usuario_actual: Usuario, nombre: str, codigo: str) -> int:
        self._exigir_admin(usuario_actual)
        depto = Departamento(nombre=nombre, codigo=codigo)
        return self.depto_dao.crear(depto)

    def listar_departamentos(self) -> list[Departamento]:
        return self.depto_dao.listar_todos()

    def crear_proyecto(self, usuario_actual: Usuario, nombre: str, descripcion: str, ubicacion: str = "", pais: str = "") -> int:
        self._exigir_admin(usuario_actual)
        proy = Proyecto(nombre=nombre, descripcion=descripcion, ubicacion=ubicacion, pais=pais)
        return self.proy_dao.crear(proy)

    def listar_proyectos(self, usuario_actual: Usuario) -> list[Proyecto]:
        if usuario_actual.es_admin():
            return self.proy_dao.listar_todos()
        return self.proy_dao.listar_por_empleado(usuario_actual.empleado_id)

    def asignar_empleado_proyecto(self, usuario_actual: Usuario, empleado_id: int, proyecto_id: int):
        self._exigir_admin(usuario_actual)
        self.emp_dao.asignar_a_proyecto(empleado_id, proyecto_id)

    # --- CRUD REGISTROS DE TIEMPO (Empleado sobre los suyos) ---

    def registrar_horas(
        self,
        usuario_actual: Usuario,
        proyecto_id: int,
        fecha_str: str,
        horas: float,
        descripcion: str = "",
    ) -> int:
        emp_id = usuario_actual.empleado_id
        if not emp_id:
            raise ValueError("Tu usuario no tiene un empleado asociado.")

        if not self.emp_dao.esta_asignado_a_proyecto(emp_id, proyecto_id):
            raise PermissionError("No estás asignado a este proyecto.")

        proyecto = self.proy_dao.obtener_por_id(proyecto_id)
        if not proyecto:
            raise ValueError("Proyecto no encontrado.")
        proyecto.validar_abierto()

        fecha = date.fromisoformat(fecha_str)
        registro = RegistroTiempo(
            proyecto=proyecto,
            empleado_id=emp_id,
            fecha=fecha,
            horas=horas,
            descripcion=descripcion,
            estado="pendiente",
        )
        return self.reg_dao.crear(registro)

    def listar_mis_registros(self, usuario_actual: Usuario) -> list[RegistroTiempo]:
        if not usuario_actual.empleado_id:
            return []
        return self.reg_dao.listar_por_empleado(usuario_actual.empleado_id)

    def corregir_y_reenviar_registro(
        self,
        usuario_actual: Usuario,
        id_registro: int,
        horas: float | None = None,
        fecha_str: str | None = None,
        descripcion: str | None = None,
    ):
        registro = self.reg_dao.obtener_por_id(id_registro)
        if not registro:
            raise ValueError("Registro de tiempo no encontrado.")
        if not usuario_actual.puede_acceder_empleado(registro.empleado_id):
            raise PermissionError("No puedes modificar registros de otro empleado.")

        fecha = date.fromisoformat(fecha_str) if fecha_str else None
        registro.corregir_y_reenviar(horas=horas, fecha=fecha, descripcion=descripcion)
        self.reg_dao.actualizar(registro)

    # --- REVISIÓN Y CIERRE DE PROYECTOS (Admin - Unidad 4) ---

    def listar_registros_pendientes(self, usuario_actual: Usuario) -> list[RegistroTiempo]:
        self._exigir_admin(usuario_actual)
        return self.reg_dao.listar_pendientes()

    def aprobar_registro(self, usuario_actual: Usuario, id_registro: int):
        self._exigir_admin(usuario_actual)
        registro = self.reg_dao.obtener_por_id(id_registro)
        if not registro:
            raise ValueError("Registro de tiempo no encontrado.")
        registro.aprobar(administrador_nombre=usuario_actual.username)
        self.reg_dao.actualizar(registro)

    def rechazar_registro(self, usuario_actual: Usuario, id_registro: int, motivo: str):
        self._exigir_admin(usuario_actual)
        registro = self.reg_dao.obtener_por_id(id_registro)
        if not registro:
            raise ValueError("Registro de tiempo no encontrado.")
        registro.rechazar(motivo=motivo, administrador_nombre=usuario_actual.username)
        self.reg_dao.actualizar(registro)

    def cerrar_proyecto(self, usuario_actual: Usuario, proyecto_id: int):
        self._exigir_admin(usuario_actual)
        proyecto = self.proy_dao.obtener_por_id(proyecto_id)
        if not proyecto:
            raise ValueError("Proyecto no encontrado.")
        registros = self.reg_dao.listar_por_proyecto(proyecto_id)
        proyecto.cerrar(registros, usuario_rol=usuario_actual.rol)
        self.proy_dao.actualizar_estado(proyecto)

    def resumen_horas_proyecto(self, usuario_actual: Usuario, proyecto_id: int) -> dict:
        self._exigir_admin(usuario_actual)
        proyecto = self.proy_dao.obtener_por_id(proyecto_id)
        if not proyecto:
            raise ValueError("Proyecto no encontrado.")
        registros = self.reg_dao.listar_por_proyecto(proyecto_id)
        return proyecto.calcular_resumen_horas(registros)