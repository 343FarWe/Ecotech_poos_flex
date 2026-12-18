# src/servicios/ecotech_service.py
from datetime import date, datetime
import re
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
    MAX_DESCRIPCION_PROYECTO = Proyecto.MAX_DESCRIPCION      # 1000
    MAX_DESCRIPCION_REGISTRO = RegistroTiempo.MAX_DESCRIPCION  # 255
    MAX_MOTIVO = RegistroTiempo.MAX_MOTIVO                   # 255
    MAX_DIRECCION = Empleado.MAX_DIRECCION                   # 150
    MAX_TELEFONO = Empleado.MAX_TELEFONO                     # 30
    MAX_COMPETENCIA = Empleado.MAX_COMPETENCIA               # 120
    MAX_UBICACION = Proyecto.MAX_UBICACION                   # 100
    MAX_PAIS = Proyecto.MAX_PAIS                             # 80
    PATRON_FECHA = re.compile(r"^\d{4}-\d{2}-\d{2}$")
    def __init__(self):
        self.depto_dao = DepartamentoDAO()
        self.emp_dao = EmpleadoDAO()
        self.proy_dao = ProyectoDAO()
        self.reg_dao = RegistroTiempoDAO()
        self.usr_dao = UsuarioDAO()

    # --- Auxiliares internos ---

    def _exigir_admin(self, usuario: Usuario):
        if not isinstance(usuario, Usuario) or not usuario.es_admin():
            raise PermissionError("Acceso denegado: esta operación requiere rol de administrador.")

    @staticmethod
    def _validar_id_positivo(valor, campo: str = "ID") -> int:
        if isinstance(valor, bool) or not isinstance(valor, int) or valor < 1:
            raise ValueError(f"El {campo} debe ser un número entero positivo.")
        return valor

    @staticmethod
    def _validar_texto_opcional(valor: str | None, max_len: int, campo: str) -> str | None:
        if valor is None:
            return None
        if not isinstance(valor, str):
            raise ValueError(f"El campo '{campo}' debe ser texto.")
        limpio = valor.strip()
        if any(ord(c) < 32 or ord(c) == 127 for c in limpio):
            raise ValueError(f"El campo '{campo}' contiene caracteres no permitidos.")
        if len(limpio) > max_len:
            raise ValueError(f"El campo '{campo}' no puede superar los {max_len} caracteres.")
        return limpio

    @classmethod
    def _parsear_fecha(cls, fecha_str: str | date, campo: str = "fecha") -> date:
        if isinstance(fecha_str, bool):
            raise ValueError(f"Debe ingresar una {campo} válida en formato AAAA-MM-DD.")
        if isinstance(fecha_str, datetime):
            return fecha_str.date()
        if isinstance(fecha_str, date):
            return fecha_str
        if not isinstance(fecha_str, str) or not fecha_str.strip():
            raise ValueError(f"Debe ingresar una {campo} válida en formato AAAA-MM-DD.")
        limpio = fecha_str.strip()
        if not cls.PATRON_FECHA.fullmatch(limpio):
            raise ValueError(f"La {campo} debe tener formato AAAA-MM-DD (ejemplo: 2026-12-18).")
        try:
            return date.fromisoformat(limpio)
        except ValueError as exc:
            raise ValueError(f"La {campo} debe tener formato AAAA-MM-DD (ejemplo: 2026-12-18).") from exc
        
    # --- CRUD DEPARTAMENTOS (Admin) ---

    def crear_departamento(
        self,
        usuario_actual: Usuario,
        nombre: str,
        codigo: str,
        gerente_id: int | None = None,
    ) -> int:
        self._exigir_admin(usuario_actual)
        nombre_ok = self._validar_texto_opcional(nombre, Departamento.MAX_NOMBRE, "nombre") or ""
        codigo_ok = self._validar_texto_opcional(codigo, Departamento.MAX_CODIGO, "código") or ""
        if gerente_id is not None:
            gerente_id = self._validar_id_positivo(gerente_id, "ID de gerente")
            if not self.emp_dao.obtener_por_id(gerente_id):
                raise ValueError(f"No existe el empleado gerente con ID {gerente_id}.")
        depto = Departamento(nombre=nombre_ok, codigo=codigo_ok, gerente_id=gerente_id)
        return self.depto_dao.crear(depto)

    def listar_departamentos(self) -> list[Departamento]:
        return self.depto_dao.listar_todos()

    def obtener_departamento(self, departamento_id: int) -> Departamento:
        departamento_id = self._validar_id_positivo(departamento_id, "ID de departamento")
        depto = self.depto_dao.obtener_por_id(departamento_id)
        if not depto:
            raise ValueError(f"No existe el departamento con ID {departamento_id}.")
        return depto

    def actualizar_departamento(
        self,
        usuario_actual: Usuario,
        departamento_id: int,
        nombre: str | None = None,
        codigo: str | None = None,
        gerente_id: int | None = None,
        quitar_gerente: bool = False,
    ) -> bool:
        self._exigir_admin(usuario_actual)
        depto = self.obtener_departamento(departamento_id)
        if nombre is not None and nombre.strip():
            depto.nombre = self._validar_texto_opcional(nombre, Departamento.MAX_NOMBRE, "nombre")
        if codigo is not None and codigo.strip():
            depto.codigo = self._validar_texto_opcional(codigo, Departamento.MAX_CODIGO, "código")
        if quitar_gerente:
            depto.gerente_id = None
        elif gerente_id is not None:
            gerente_id = self._validar_id_positivo(gerente_id, "ID de gerente")
            if not self.emp_dao.obtener_por_id(gerente_id):
                raise ValueError(f"No existe el empleado gerente con ID {gerente_id}.")
            depto.gerente_id = gerente_id
        return self.depto_dao.actualizar(depto)

    def eliminar_departamento(self, usuario_actual: Usuario, departamento_id: int) -> bool:
        self._exigir_admin(usuario_actual)
        self.obtener_departamento(departamento_id)
        return self.depto_dao.eliminar(departamento_id)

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
        direccion: str | None = None,
        telefono: str | None = None,
        fecha_contrato_str: str | None = None,
        competencia: str | None = None,
    ) -> int:
        self._exigir_admin(usuario_actual)

        # Validar credenciales antes de tocar la base de datos para evitar huérfanos
        username_limpio = Usuario.validar_username(username)
        Usuario.validar_password_plano(password_plano)
        if self.usr_dao.obtener_por_username(username_limpio) is not None:
            raise ValueError(f"El nombre de usuario '{username_limpio}' ya está en uso.")

        depto = self.obtener_departamento(departamento_id) if departamento_id is not None else None
        fecha_contrato = (
            self._parsear_fecha(fecha_contrato_str, "fecha de contrato")
            if fecha_contrato_str
            else None
        )
        direccion_ok = self._validar_texto_opcional(direccion, self.MAX_DIRECCION, "dirección") or None
        telefono_ok = self._validar_texto_opcional(telefono, self.MAX_TELEFONO, "teléfono") or None
        competencia_ok = self._validar_texto_opcional(competencia, self.MAX_COMPETENCIA, "competencia") or None

        nuevo_emp = Empleado(
            nombre=self._validar_texto_opcional(nombre, Empleado.MAX_NOMBRE, "nombre") or "",
            correo=self._validar_texto_opcional(correo, Empleado.MAX_CORREO, "correo") or "",
            direccion=direccion_ok,
            telefono=telefono_ok,
            fecha_contrato=fecha_contrato,
            salario=salario,
            competencia=competencia_ok,
            departamento=depto,
            rol=rol,
        )
        emp_id = self.emp_dao.crear(nuevo_emp)

        try:
            nuevo_usr = Usuario.crear_con_password(
                username=username_limpio,
                password_plano=password_plano,
                rol=nuevo_emp.rol,
                empleado_id=emp_id,
            )
            self.usr_dao.crear(nuevo_usr)
        except Exception:
            # Reversión manual si falla la creación del usuario
            try:
                self.emp_dao.eliminar(emp_id)
            except Exception:
                pass
            raise

        return emp_id

    def listar_empleados(self, usuario_actual: Usuario) -> list[Empleado]:
        self._exigir_admin(usuario_actual)
        return self.emp_dao.listar_todos()

    def obtener_empleado(self, usuario_actual: Usuario, empleado_id: int) -> Empleado:
        empleado_id = self._validar_id_positivo(empleado_id, "ID de empleado")
        if not usuario_actual.puede_acceder_empleado(empleado_id):
            raise PermissionError("No tienes permiso para consultar datos de otro empleado.")
        emp = self.emp_dao.obtener_por_id(empleado_id)
        if not emp:
            raise ValueError(f"No existe el empleado con ID {empleado_id}.")
        return emp

    def actualizar_empleado(
        self,
        usuario_actual: Usuario,
        empleado_id: int,
        nombre: str | None = None,
        correo: str | None = None,
        direccion: str | None = None,
        telefono: str | None = None,
        fecha_contrato_str: str | None = None,
        salario: float | None = None,
        competencia: str | None = None,
        departamento_id: int | None = None,
        quitar_departamento: bool = False,
        rol: str | None = None,
    ) -> bool:
        self._exigir_admin(usuario_actual)
        empleado_id = self._validar_id_positivo(empleado_id, "ID de empleado")
        emp = self.emp_dao.obtener_por_id(empleado_id)
        if not emp:
            raise ValueError(f"No existe el empleado con ID {empleado_id}.")

        if nombre is not None and nombre.strip():
            emp.nombre = self._validar_texto_opcional(nombre, Empleado.MAX_NOMBRE, "nombre")
        if correo is not None and correo.strip():
            emp.correo = self._validar_texto_opcional(correo, Empleado.MAX_CORREO, "correo")
        if direccion is not None:
            emp.direccion = self._validar_texto_opcional(direccion, self.MAX_DIRECCION, "dirección") or None
        if telefono is not None:
            emp.telefono = self._validar_texto_opcional(telefono, self.MAX_TELEFONO, "teléfono") or None
        if fecha_contrato_str is not None and fecha_contrato_str.strip():
            emp.fecha_contrato = self._parsear_fecha(fecha_contrato_str, "fecha de contrato")
        if salario is not None:
            emp.salario = salario
        if competencia is not None:
            emp.competencia = self._validar_texto_opcional(competencia, self.MAX_COMPETENCIA, "competencia") or None
        if quitar_departamento:
            emp.departamento = None
        elif departamento_id is not None:
            emp.departamento = self.obtener_departamento(departamento_id)

        usuarios_asociados = []
        nuevo_rol = None
        if rol is not None and rol.strip():
            nuevo_rol = rol.strip().lower()
            emp.rol = nuevo_rol
            usuarios_asociados = [
                u for u in self.usr_dao.listar_todos() if u.empleado_id == emp.id
            ]
            for u in usuarios_asociados:
                self._validar_no_ultimo_admin(u, nuevo_rol)

        # Persistir empleado primero para evitar desincronizar usuario si falla correo duplicado
        actualizado = self.emp_dao.actualizar(emp)
        if actualizado and nuevo_rol is not None:
            for u in usuarios_asociados:
                self.usr_dao.actualizar_rol(u.id, nuevo_rol)
        return actualizado

    def eliminar_empleado(self, usuario_actual: Usuario, empleado_id: int) -> bool:
        self._exigir_admin(usuario_actual)
        empleado_id = self._validar_id_positivo(empleado_id, "ID de empleado")
        if usuario_actual.empleado_id == empleado_id:
            raise ValueError("No puedes eliminar tu propia ficha de empleado mientras tienes la sesión activa.")
        if not self.emp_dao.obtener_por_id(empleado_id):
            raise ValueError(f"No existe el empleado con ID {empleado_id}.")
        return self.emp_dao.eliminar(empleado_id)

    def consultar_mi_perfil(self, usuario_actual: Usuario) -> dict:
        if usuario_actual.empleado_id is None:
            return {"username": usuario_actual.username, "rol": usuario_actual.rol}
        emp = self.emp_dao.obtener_por_id(usuario_actual.empleado_id)
        if not emp:
            raise ValueError("No se encontró la ficha de empleado asociada.")
        return emp.consultar_perfil()

    # --- CRUD USUARIOS (Admin) ---

    def _validar_no_ultimo_admin(self, usuario_obj: Usuario, nuevo_rol: str):
        if usuario_obj.es_admin() and nuevo_rol != "admin":
            admins_restantes = [
                u for u in self.usr_dao.listar_todos()
                if u.es_admin() and u.id != usuario_obj.id
            ]
            if not admins_restantes:
                raise ValueError("No puedes quitarle el rol al único administrador del sistema.")

    def listar_usuarios(self, usuario_actual: Usuario) -> list[Usuario]:
        self._exigir_admin(usuario_actual)
        return self.usr_dao.listar_todos()

    def cambiar_rol_usuario(self, usuario_actual: Usuario, usuario_id: int, nuevo_rol: str) -> bool:
        self._exigir_admin(usuario_actual)
        usuario_id = self._validar_id_positivo(usuario_id, "ID de usuario")
        if not isinstance(nuevo_rol, str):
            raise ValueError("El rol debe ser texto.")
        rol_limpio = nuevo_rol.strip().lower()
        if rol_limpio not in Usuario.ROLES_VALIDOS:
            raise ValueError(f"Rol inválido. Permitidos: {', '.join(Usuario.ROLES_VALIDOS)}.")

        objetivo = next((u for u in self.usr_dao.listar_todos() if u.id == usuario_id), None)
        if not objetivo:
            raise ValueError(f"No existe el usuario con ID {usuario_id}.")

        self._validar_no_ultimo_admin(objetivo, rol_limpio)
        actualizado = self.usr_dao.actualizar_rol(usuario_id, rol_limpio)

        if actualizado and objetivo.empleado_id is not None:
            emp = self.emp_dao.obtener_por_id(objetivo.empleado_id)
            if emp:
                emp.rol = rol_limpio
                self.emp_dao.actualizar(emp)
        return actualizado

    def eliminar_usuario(self, usuario_actual: Usuario, usuario_id: int) -> bool:
        self._exigir_admin(usuario_actual)
        usuario_id = self._validar_id_positivo(usuario_id, "ID de usuario")
        if usuario_actual.id == usuario_id:
            raise ValueError("No puedes eliminar tu propio usuario en sesión.")
        objetivo = next((u for u in self.usr_dao.listar_todos() if u.id == usuario_id), None)
        if not objetivo:
            raise ValueError(f"No existe el usuario con ID {usuario_id}.")
        self._validar_no_ultimo_admin(objetivo, "inactivo")
        return self.usr_dao.eliminar(usuario_id)

    # --- CRUD PROYECTOS Y ASIGNACIONES (Admin) ---

    def crear_proyecto(
        self,
        usuario_actual: Usuario,
        nombre: str,
        descripcion: str = "",
        ubicacion: str = "",
        pais: str = "",
        fecha_inicio_str: str | None = None,
    ) -> int:
        self._exigir_admin(usuario_actual)
        fecha_inicio = (
            self._parsear_fecha(fecha_inicio_str, "fecha de inicio")
            if fecha_inicio_str
            else date.today()
        )
        proy = Proyecto(
            nombre=self._validar_texto_opcional(nombre, Proyecto.MAX_NOMBRE, "nombre") or "",
            descripcion=self._validar_texto_opcional(descripcion, self.MAX_DESCRIPCION_PROYECTO, "descripción") or "",
            fecha_inicio=fecha_inicio,
            ubicacion=self._validar_texto_opcional(ubicacion, self.MAX_UBICACION, "ubicación") or "",
            pais=self._validar_texto_opcional(pais, self.MAX_PAIS, "país") or "",
        )
        return self.proy_dao.crear(proy)

    def listar_proyectos(self, usuario_actual: Usuario) -> list[Proyecto]:
        if usuario_actual.es_admin():
            return self.proy_dao.listar_todos()
        if not usuario_actual.empleado_id:
            return []
        return self.proy_dao.listar_por_empleado(usuario_actual.empleado_id)

    def obtener_proyecto(self, proyecto_id: int) -> Proyecto:
        proyecto_id = self._validar_id_positivo(proyecto_id, "ID de proyecto")
        proy = self.proy_dao.obtener_por_id(proyecto_id)
        if not proy:
            raise ValueError(f"No existe el proyecto con ID {proyecto_id}.")
        return proy

    def actualizar_proyecto(
        self,
        usuario_actual: Usuario,
        proyecto_id: int,
        nombre: str | None = None,
        descripcion: str | None = None,
        ubicacion: str | None = None,
        pais: str | None = None,
        fecha_inicio_str: str | None = None,
        fecha_cierre_str: str | None = None,
    ) -> bool:
        self._exigir_admin(usuario_actual)
        proyecto = self.obtener_proyecto(proyecto_id)

        if nombre is not None and nombre.strip():
            proyecto.nombre = self._validar_texto_opcional(nombre, Proyecto.MAX_NOMBRE, "nombre")
        if descripcion is not None:
            proyecto.descripcion = self._validar_texto_opcional(descripcion, self.MAX_DESCRIPCION_PROYECTO, "descripción") or ""
        if ubicacion is not None:
            proyecto.ubicacion = self._validar_texto_opcional(ubicacion, self.MAX_UBICACION, "ubicación") or None
        if pais is not None:
            proyecto.pais = self._validar_texto_opcional(pais, self.MAX_PAIS, "país") or None

        nueva_inicio = (
            self._parsear_fecha(fecha_inicio_str, "fecha de inicio")
            if fecha_inicio_str
            else proyecto.fecha_inicio
        )
        nueva_cierre = (
            self._parsear_fecha(fecha_cierre_str, "fecha de cierre")
            if fecha_cierre_str
            else proyecto.fecha_cierre
        )

        if nueva_cierre is not None and nueva_inicio > nueva_cierre:
            raise ValueError("La fecha de inicio no puede ser posterior a la fecha de cierre.")

        # Verificar coherencia con registros de horas ya guardados
        registros = self.reg_dao.listar_por_proyecto(proyecto_id)
        if registros:
            fecha_min = min(r.fecha for r in registros)
            fecha_max = max(r.fecha for r in registros)
            if nueva_inicio > fecha_min:
                raise ValueError(
                    f"No puedes fijar la fecha de inicio después del primer registro de horas ({fecha_min})."
                )
            if nueva_cierre is not None and nueva_cierre < fecha_max:
                raise ValueError(
                    f"No puedes fijar la fecha de cierre antes del último registro de horas ({fecha_max})."
                )

        proyecto._fecha_cierre = None
        proyecto.fecha_inicio = nueva_inicio
        proyecto.fecha_cierre = nueva_cierre
        return self.proy_dao.actualizar(proyecto)

    def eliminar_proyecto(self, usuario_actual: Usuario, proyecto_id: int) -> bool:
        self._exigir_admin(usuario_actual)
        self.obtener_proyecto(proyecto_id)
        return self.proy_dao.eliminar(proyecto_id)

    def asignar_empleado_proyecto(self, usuario_actual: Usuario, empleado_id: int, proyecto_id: int) -> bool:
        self._exigir_admin(usuario_actual)
        empleado_id = self._validar_id_positivo(empleado_id, "ID de empleado")
        proyecto_id = self._validar_id_positivo(proyecto_id, "ID de proyecto")
        if not self.emp_dao.obtener_por_id(empleado_id):
            raise ValueError(f"No existe el empleado con ID {empleado_id}.")
        self.obtener_proyecto(proyecto_id)
        if self.emp_dao.esta_asignado_a_proyecto(empleado_id, proyecto_id):
            return False
        self.emp_dao.asignar_a_proyecto(empleado_id, proyecto_id)
        return True

    # --- CRUD REGISTROS DE TIEMPO (Empleado y Admin) ---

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
        proyecto_id = self._validar_id_positivo(proyecto_id, "ID de proyecto")

        if not self.emp_dao.esta_asignado_a_proyecto(emp_id, proyecto_id):
            raise PermissionError("No estás asignado a este proyecto.")

        proyecto = self.obtener_proyecto(proyecto_id)
        proyecto.validar_abierto()

        fecha = self._parsear_fecha(fecha_str, "fecha del registro")
        desc_ok = self._validar_texto_opcional(descripcion, self.MAX_DESCRIPCION_REGISTRO, "descripción") or ""
        registro = RegistroTiempo(
            proyecto=proyecto,
            empleado_id=emp_id,
            fecha=fecha,
            horas=horas,
            descripcion=desc_ok,
            estado="pendiente",
        )
        return self.reg_dao.crear(registro)

    def listar_mis_registros(self, usuario_actual: Usuario) -> list[RegistroTiempo]:
        if not usuario_actual.empleado_id:
            return []
        return self.reg_dao.listar_por_empleado(usuario_actual.empleado_id)

    def listar_todos_los_registros(self, usuario_actual: Usuario) -> list[RegistroTiempo]:
        self._exigir_admin(usuario_actual)
        return self.reg_dao.listar_todos()

    def listar_registros_por_proyecto(self, usuario_actual: Usuario, proyecto_id: int) -> list[RegistroTiempo]:
        self._exigir_admin(usuario_actual)
        self.obtener_proyecto(proyecto_id)
        return self.reg_dao.listar_por_proyecto(proyecto_id)

    def corregir_y_reenviar_registro(
        self,
        usuario_actual: Usuario,
        id_registro: int,
        horas: float | None = None,
        fecha_str: str | None = None,
        descripcion: str | None = None,
    ):
        id_registro = self._validar_id_positivo(id_registro, "ID de registro")
        registro = self.reg_dao.obtener_por_id(id_registro)
        if not registro:
            raise ValueError("Registro de tiempo no encontrado.")
        if not usuario_actual.puede_acceder_empleado(registro.empleado_id):
            raise PermissionError("No puedes modificar registros de otro empleado.")

        fecha = self._parsear_fecha(fecha_str, "fecha del registro") if fecha_str else None
        desc_ok = (
            self._validar_texto_opcional(descripcion, self.MAX_DESCRIPCION_REGISTRO, "descripción")
            if descripcion is not None
            else None
        )
        registro.corregir_y_reenviar(horas=horas, fecha=fecha, descripcion=desc_ok)
        self.reg_dao.actualizar(registro)

    def eliminar_registro(self, usuario_actual: Usuario, id_registro: int) -> bool:
        id_registro = self._validar_id_positivo(id_registro, "ID de registro")
        registro = self.reg_dao.obtener_por_id(id_registro)
        if not registro:
            raise ValueError("Registro de tiempo no encontrado.")
        if not usuario_actual.puede_acceder_empleado(registro.empleado_id):
            raise PermissionError("No puedes eliminar registros de otro empleado.")
        if registro.proyecto.esta_cerrado:
            raise ValueError("No se puede eliminar un registro de un proyecto cerrado.")
        if not usuario_actual.es_admin() and registro.estado == "aprobado":
            raise PermissionError("Un empleado no puede eliminar registros ya aprobados.")
        return self.reg_dao.eliminar(id_registro)

    # --- REVISIÓN Y CIERRE DE PROYECTOS (Admin - Unidad 4) ---

    def listar_registros_pendientes(self, usuario_actual: Usuario) -> list[RegistroTiempo]:
        self._exigir_admin(usuario_actual)
        return self.reg_dao.listar_pendientes()

    def aprobar_registro(self, usuario_actual: Usuario, id_registro: int):
        self._exigir_admin(usuario_actual)
        id_registro = self._validar_id_positivo(id_registro, "ID de registro")
        registro = self.reg_dao.obtener_por_id(id_registro)
        if not registro:
            raise ValueError("Registro de tiempo no encontrado.")
        registro.aprobar(administrador_nombre=usuario_actual.username)
        self.reg_dao.actualizar(registro)

    def rechazar_registro(self, usuario_actual: Usuario, id_registro: int, motivo: str):
        self._exigir_admin(usuario_actual)
        id_registro = self._validar_id_positivo(id_registro, "ID de registro")
        motivo_ok = self._validar_texto_opcional(motivo, self.MAX_MOTIVO, "motivo de rechazo") or ""
        registro = self.reg_dao.obtener_por_id(id_registro)
        if not registro:
            raise ValueError("Registro de tiempo no encontrado.")
        registro.rechazar(motivo=motivo_ok, administrador_nombre=usuario_actual.username)
        self.reg_dao.actualizar(registro)

    def cerrar_proyecto(
        self,
        usuario_actual: Usuario,
        proyecto_id: int,
        fecha_cierre_str: str | None = None,
    ):
        self._exigir_admin(usuario_actual)
        proyecto = self.obtener_proyecto(proyecto_id)
        registros = self.reg_dao.listar_por_proyecto(proyecto_id)
        fecha_cierre = (
            self._parsear_fecha(fecha_cierre_str, "fecha de cierre")
            if fecha_cierre_str
            else date.today()
        )
        if registros:
            ultima_fecha = max(r.fecha for r in registros)
            if fecha_cierre < ultima_fecha:
                raise ValueError(
                    f"La fecha de cierre ({fecha_cierre}) no puede ser anterior al último registro de horas ({ultima_fecha})."
                )
        proyecto.cerrar(registros, usuario_rol=usuario_actual.rol, fecha_cierre=fecha_cierre)
        self.proy_dao.actualizar_estado(proyecto)

    def resumen_horas_proyecto(self, usuario_actual: Usuario, proyecto_id: int) -> dict:
        self._exigir_admin(usuario_actual)
        proyecto = self.obtener_proyecto(proyecto_id)
        registros = self.reg_dao.listar_por_proyecto(proyecto_id)
        return proyecto.calcular_resumen_horas(registros)