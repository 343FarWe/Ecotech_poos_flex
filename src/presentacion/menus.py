# src/presentacion/menus.py
from datetime import date
from getpass import getpass
import math

from persistencia.crear_bd import crear_tablas
from persistencia.semillas import cargar_semillas
from servicios.api_externa_service import ApiExternaService
from servicios.auth_service import AuthService
from servicios.ecotech_service import EcoTechService


MAX_INT_BD = 2_147_483_647


# --- Utilidades defensivas de entrada y visualización ---

def _tiene_caracteres_control(texto: str) -> bool:
    return any(ord(c) < 32 or ord(c) == 127 for c in texto)


def _leer_texto(
    mensaje: str,
    permitir_vacio: bool = False,
    max_len: int = 200,
    nombre_campo: str = "campo",
) -> str | None:
    texto = input(mensaje).strip()
    if not texto:
        if permitir_vacio:
            return None
        raise ValueError(f"El {nombre_campo} no puede estar vacío.")
    if _tiene_caracteres_control(texto):
        raise ValueError(f"El {nombre_campo} contiene caracteres no permitidos.")
    if len(texto) > max_len:
        raise ValueError(f"El {nombre_campo} no puede superar los {max_len} caracteres.")
    return texto


def _leer_password(mensaje: str, max_len: int = 128) -> str:
    clave = getpass(mensaje)
    if len(clave) > max_len:
        raise ValueError(f"La contraseña no puede superar los {max_len} caracteres.")
    return clave


def _leer_entero(
    mensaje: str,
    permitir_vacio: bool = False,
    minimo: int = 1,
    maximo: int = MAX_INT_BD,
    nombre_campo: str = "valor",
) -> int | None:
    texto = input(mensaje).strip()
    if permitir_vacio and not texto:
        return None
    if len(texto) > 20:
        raise ValueError(f"El {nombre_campo} ingresado es demasiado largo.")
    try:
        valor = int(texto)
    except ValueError as exc:
        raise ValueError(f"Debe ingresar un número entero válido para {nombre_campo}.") from exc
    if valor < minimo or valor > maximo:
        raise ValueError(f"El {nombre_campo} debe estar entre {minimo} y {maximo}.")
    return valor


def _leer_float(
    mensaje: str,
    permitir_vacio: bool = False,
    minimo: float | None = None,
    maximo: float | None = None,
    nombre_campo: str = "valor",
) -> float | None:
    texto = input(mensaje).strip().replace(",", ".")
    if permitir_vacio and not texto:
        return None
    if len(texto) > 40:
        raise ValueError(f"El {nombre_campo} ingresado es demasiado largo.")
    try:
        valor = float(texto)
    except ValueError as exc:
        raise ValueError(f"Debe ingresar un valor numérico válido para {nombre_campo}.") from exc
    if not math.isfinite(valor):
        raise ValueError(f"El {nombre_campo} debe ser un número finito (no NaN ni infinito).")
    if minimo is not None and valor < minimo:
        raise ValueError(f"El {nombre_campo} no puede ser menor a {minimo}.")
    if maximo is not None and valor > maximo:
        raise ValueError(f"El {nombre_campo} no puede superar {maximo}.")
    return valor


def _leer_fecha(
    mensaje: str,
    permitir_vacio: bool = False,
    nombre_campo: str = "fecha",
) -> str | None:
    texto = _leer_texto(mensaje, permitir_vacio=permitir_vacio, max_len=20, nombre_campo=nombre_campo)
    if texto is None:
        return None
    try:
        fecha_ok = date.fromisoformat(texto)
        return fecha_ok.isoformat()
    except ValueError as exc:
        raise ValueError(
            f"La {nombre_campo} debe tener formato AAAA-MM-DD válido (ej. 2026-12-18)."
        ) from exc


def _confirmar(mensaje: str) -> bool:
    resp = input(f"{mensaje} (s/n): ").strip().lower()
    return resp in ("s", "si", "sí")


def _manejar_error(error: Exception) -> None:
    if isinstance(error, (ValueError, TypeError, PermissionError, RuntimeError, OverflowError)):
        print(f"Aviso: {error}")
    else:
        print("Aviso: Ocurrió un error inesperado y la operación fue cancelada de forma segura.")


def _imprimir_proyecto(p) -> None:
    cierre = f" | Cierre: {p.fecha_cierre}" if p.fecha_cierre else ""
    ubic = f" | {p.ubicacion}, {p.pais}" if p.ubicacion or p.pais else ""
    print(f"  {p}{cierre}{ubic}")


def _imprimir_registro(r, incluir_empleado: bool = True) -> None:
    prefijo = f"[ID {r.id_registro}] "
    if incluir_empleado and r.empleado_nombre:
        prefijo += f"{r.empleado_nombre} | "
    print(f"  {prefijo}{r.proyecto.nombre} ({r.proyecto.estado}) | {r}")
    if r.revisado_por or r.fecha_revision:
        print(
            f"      Última revisión: {r.revisado_por or 'N/A'} "
            f"el {r.fecha_revision or 'N/A'}"
        )


def _imprimir_clima(res: dict) -> None:
    if res.get("ok"):
        print(
            f"\nClima en {res['ciudad']}: {res['temperatura_c']}°C, "
            f"{res['estado']} (Humedad: {res['humedad']}%)"
        )
        if res.get("fuente"):
            print(f"Fuente: {res['fuente']}")
    else:
        print(f"\n{res.get('mensaje', 'No fue posible obtener el clima.')}")
        if res.get("detalle"):
            print(f"Detalle técnico: {res['detalle']}")


def _imprimir_indicadores(res: dict) -> None:
    if res.get("ok"):
        print(f"\nIndicadores económicos (Fuente: {res.get('fuente', 'API')})")
        for nombre, datos in res["indicadores"].items():
            print(f"  - {nombre}: ${datos['valor']} CLP (Fecha: {datos['fecha']})")
    else:
        print(f"\n{res.get('mensaje', 'No fue posible obtener los indicadores.')}")
        if res.get("detalle"):
            print(f"Detalle técnico: {res['detalle']}")


def _opcion_consultar_clima() -> None:
    ciudad = _leer_texto(
        "Ciudad a consultar (ej. La Serena, Santiago, Antofagasta): ",
        max_len=ApiExternaService.MAX_CIUDAD,
        nombre_campo="ciudad",
    )
    lat = None
    lon = None
    if _confirmar("¿Desea ingresar coordenadas manuales (lat/lon)?"):
        lat = _leer_float("Latitud (-90 a 90): ", minimo=-90.0, maximo=90.0, nombre_campo="latitud")
        lon = _leer_float("Longitud (-180 a 180): ", minimo=-180.0, maximo=180.0, nombre_campo="longitud")
    res = ApiExternaService.consultar_clima(ciudad, latitud=lat, longitud=lon)
    _imprimir_clima(res)


def _opcion_consultar_indicadores() -> None:
    res = ApiExternaService.consultar_indicadores()
    _imprimir_indicadores(res)


# --- Autenticación, autorregistro y semillas ---

def solicitar_login(auth_service: AuthService):
    print("\n--- INICIAR SESIÓN ---")
    username = input("Usuario: ").strip()
    password = getpass("Contraseña: ")
    return auth_service.iniciar_sesion(username, password)


def _opcion_registrar_usuario(auth_service: AuthService, service: EcoTechService) -> None:
    print("\n--- REGISTRAR NUEVO USUARIO (ROL: EMPLEADO) ---")
    print("Por seguridad, el registro público siempre asigna el rol 'empleado'.")

    if not crear_tablas():
        raise RuntimeError("No se pudo preparar la base de datos para el registro.")

    nombre = _leer_texto("Nombre completo: ", max_len=80, nombre_campo="nombre")
    correo = _leer_texto("Correo electrónico: ", max_len=150, nombre_campo="correo")
    username = _leer_texto(
        "Nombre de usuario (mín. 3, máx. 50, sin espacios): ",
        max_len=50,
        nombre_campo="nombre de usuario",
    )
    clave = _leer_password("Contraseña (mín. 6 caracteres): ")
    clave2 = _leer_password("Confirmar contraseña: ")

    direccion = _leer_texto("Dirección (opcional): ", permitir_vacio=True, max_len=200, nombre_campo="dirección")
    telefono = _leer_texto("Teléfono (opcional): ", permitir_vacio=True, max_len=30, nombre_campo="teléfono")
    fecha_contrato = _leer_fecha(
        "Fecha de contrato AAAA-MM-DD (opcional): ",
        permitir_vacio=True,
        nombre_campo="fecha de contrato",
    )
    competencia = _leer_texto(
        "Competencia / especialidad (opcional): ",
        permitir_vacio=True,
        max_len=120,
        nombre_campo="competencia",
    )

    depto_id = None
    deptos = service.listar_departamentos()
    if deptos:
        print("Departamentos disponibles:")
        for d in deptos:
            print(f"  [{d.id}] {d}")
        depto_id = _leer_entero(
            "ID Departamento (Enter para omitir): ",
            permitir_vacio=True,
            nombre_campo="ID de departamento",
        )

    emp_id = auth_service.registrar_usuario_publico(
        nombre=nombre,
        correo=correo,
        username=username,
        password_plano=clave,
        password_confirmacion=clave2,
        direccion=direccion,
        telefono=telefono,
        fecha_contrato_str=fecha_contrato,
        competencia=competencia,
        departamento_id=depto_id,
    )
    print(f"\nCuenta creada correctamente (ID Empleado: {emp_id}, rol: empleado).")
    print("Ahora puedes elegir la opción 1 para iniciar sesión.")


def _opcion_cargar_semillas() -> None:
    print("\n--- CARGAR DATOS DE EJEMPLO (SEMILLAS) ---")
    if not crear_tablas():
        print("Aviso: No se pudo crear o verificar el esquema de la base de datos.")
        return

    resumen = cargar_semillas()
    if not isinstance(resumen, dict):
        print("Semillas ejecutadas correctamente.")
        return

    total_nuevos = sum(resumen.values())
    print(f"Resultado: {resumen}")
    if total_nuevos == 0:
        print(
            "Los datos semilla ya existían. No se duplicaron registros ni se sobrescribieron "
            "las contraseñas actuales (si deseas reiniciarlas desde .env, borra la BD local y vuelve a cargar)."
        )
    else:
        print("Datos iniciales cargados correctamente.")
        if resumen.get("usuarios", 0) > 0:
            print(
                "Cuentas semilla creadas: 'admin' (ADMIN_PASSWORD), 'anaperez' y 'luissoto' "
                "(DEMO_EMPLEADO_PASSWORD) según tu archivo .env."
            )


def menu_acceso(auth_service: AuthService, service: EcoTechService):
    """Menú inicial antes de iniciar sesión. Retorna un Usuario autenticado o None para salir."""
    while True:
        print("\n==========================================")
        print("      BIENVENIDO A ECOTECH SOLUTIONS      ")
        print("==========================================")
        print("1. Iniciar sesión")
        print("2. Registrar nuevo usuario (rol: empleado)")
        print("3. Cargar datos de ejemplo (semillas)")
        print("0. Salir")
        op = input("Seleccione una opción: ").strip()

        try:
            if op == "1":
                return solicitar_login(auth_service)
            elif op == "2":
                _opcion_registrar_usuario(auth_service, service)
            elif op == "3":
                _opcion_cargar_semillas()
            elif op == "0":
                return None
            else:
                print("Opción inválida. Ingrese 1, 2, 3 o 0.")
        except (ValueError, TypeError, PermissionError, RuntimeError, OverflowError) as error:
            print(f"\nError de acceso: {error}")
        except Exception:
            print("\nError inesperado controlado. Intente nuevamente.")


# --- Submenús Administrador ---

def _submenu_departamentos(usuario, service: EcoTechService) -> None:
    while True:
        print("\n--- GESTIÓN DE DEPARTAMENTOS ---")
        print("1. Listar departamentos")
        print("2. Crear departamento")
        print("3. Actualizar departamento")
        print("4. Eliminar departamento")
        print("0. Volver")
        op = input("Seleccione una opción: ").strip()

        try:
            if op == "1":
                deptos = service.listar_departamentos()
                if not deptos:
                    print("No hay departamentos registrados.")
                for d in deptos:
                    print(f"  [{d.id}] {d}")

            elif op == "2":
                nombre = _leer_texto("Nombre: ", max_len=80, nombre_campo="nombre")
                codigo = _leer_texto("Código: ", max_len=20, nombre_campo="código")
                empleados = service.listar_empleados(usuario)
                gerente_id = None
                if empleados:
                    print("Empleados disponibles para gerente (opcional):")
                    for e in empleados:
                        print(f"  {e}")
                    gerente_id = _leer_entero(
                        "ID Gerente (Enter para omitir): ",
                        permitir_vacio=True,
                        nombre_campo="ID de gerente",
                    )
                nuevo_id = service.crear_departamento(usuario, nombre, codigo, gerente_id=gerente_id)
                print(f"Departamento creado correctamente (ID: {nuevo_id}).")

            elif op == "3":
                deptos = service.listar_departamentos()
                if not deptos:
                    print("No hay departamentos para actualizar.")
                    continue
                for d in deptos:
                    print(f"  [{d.id}] {d}")
                depto_id = _leer_entero("ID del departamento a actualizar: ", nombre_campo="ID de departamento")
                nombre = _leer_texto(
                    "Nuevo nombre (Enter para mantener): ",
                    permitir_vacio=True,
                    max_len=80,
                    nombre_campo="nombre",
                )
                codigo = _leer_texto(
                    "Nuevo código (Enter para mantener): ",
                    permitir_vacio=True,
                    max_len=20,
                    nombre_campo="código",
                )

                empleados = service.listar_empleados(usuario)
                for e in empleados:
                    print(f"  {e}")
                ger_txt = input("Nuevo ID Gerente ('-' para quitar, Enter para mantener): ").strip()
                quitar_gerente = ger_txt == "-"
                gerente_id = None
                if ger_txt and not quitar_gerente:
                    try:
                        gerente_id = int(ger_txt)
                    except ValueError as exc:
                        raise ValueError("El ID de gerente debe ser un entero positivo o '-'.") from exc
                    if gerente_id < 1 or gerente_id > MAX_INT_BD:
                        raise ValueError("El ID de gerente debe ser un entero positivo.")

                if service.actualizar_departamento(
                    usuario,
                    depto_id,
                    nombre=nombre,
                    codigo=codigo,
                    gerente_id=gerente_id,
                    quitar_gerente=quitar_gerente,
                ):
                    print("Departamento actualizado correctamente.")
                else:
                    print("No se realizaron cambios.")

            elif op == "4":
                deptos = service.listar_departamentos()
                if not deptos:
                    print("No hay departamentos para eliminar.")
                    continue
                for d in deptos:
                    print(f"  [{d.id}] {d}")
                depto_id = _leer_entero("ID del departamento a eliminar: ", nombre_campo="ID de departamento")
                if _confirmar(f"¿Confirma eliminar el departamento ID {depto_id}?"):
                    if service.eliminar_departamento(usuario, depto_id):
                        print("Departamento eliminado correctamente.")
                    else:
                        print("No se encontró el departamento para eliminar.")

            elif op == "0":
                break
            else:
                print("Opción inválida.")
        except Exception as error:
            _manejar_error(error)


def _submenu_empleados(usuario, service: EcoTechService) -> None:
    while True:
        print("\n--- GESTIÓN DE EMPLEADOS ---")
        print("1. Listar empleados")
        print("2. Ver detalle de un empleado")
        print("3. Crear empleado con su usuario")
        print("4. Actualizar empleado")
        print("5. Eliminar empleado")
        print("0. Volver")
        op = input("Seleccione una opción: ").strip()

        try:
            if op == "1":
                empleados = service.listar_empleados(usuario)
                if not empleados:
                    print("No hay empleados registrados.")
                for e in empleados:
                    print(f"  {e}")

            elif op == "2":
                empleados = service.listar_empleados(usuario)
                if not empleados:
                    print("No hay empleados registrados.")
                    continue
                for e in empleados:
                    print(f"  {e}")
                emp_id = _leer_entero("ID del empleado: ", nombre_campo="ID de empleado")
                emp = service.obtener_empleado(usuario, emp_id)
                print("\nDetalle del empleado:")
                for k, v in emp.consultar_perfil().items():
                    print(f"  - {k}: {v if v is not None else 'No registrado'}")

            elif op == "3":
                nombre = _leer_texto("Nombre: ", max_len=80, nombre_campo="nombre")
                correo = _leer_texto("Correo: ", max_len=150, nombre_campo="correo")
                username = _leer_texto(
                    "Usuario login (mín. 3 caracteres, sin espacios): ",
                    max_len=50,
                    nombre_campo="nombre de usuario",
                )
                clave = _leer_password("Contraseña inicial (mín. 6 caracteres): ")
                clave2 = _leer_password("Confirmar contraseña inicial: ")
                if clave != clave2:
                    raise ValueError("Las contraseñas no coinciden.")

                salario = _leer_float("Salario [0]: ", permitir_vacio=True, minimo=0.0, nombre_campo="salario")
                salario = 0.0 if salario is None else salario
                direccion = _leer_texto("Dirección (opcional): ", permitir_vacio=True, max_len=200, nombre_campo="dirección")
                telefono = _leer_texto("Teléfono (opcional): ", permitir_vacio=True, max_len=30, nombre_campo="teléfono")
                fecha_contrato = _leer_fecha(
                    "Fecha de contrato AAAA-MM-DD (opcional): ",
                    permitir_vacio=True,
                    nombre_campo="fecha de contrato",
                )
                competencia = _leer_texto(
                    "Competencia / especialidad (opcional): ",
                    permitir_vacio=True,
                    max_len=120,
                    nombre_campo="competencia",
                )

                depto_id = None
                deptos = service.listar_departamentos()
                if deptos:
                    print("Departamentos disponibles:")
                    for d in deptos:
                        print(f"  [{d.id}] {d}")
                    depto_id = _leer_entero(
                        "ID Departamento (Enter para omitir): ",
                        permitir_vacio=True,
                        nombre_campo="ID de departamento",
                    )

                rol = _leer_texto(
                    "Rol (admin/empleado) [empleado]: ",
                    permitir_vacio=True,
                    max_len=20,
                    nombre_campo="rol",
                ) or "empleado"

                nuevo_id = service.crear_empleado_con_usuario(
                    usuario_actual=usuario,
                    nombre=nombre,
                    correo=correo,
                    username=username,
                    password_plano=clave,
                    salario=salario,
                    departamento_id=depto_id,
                    rol=rol,
                    direccion=direccion,
                    telefono=telefono,
                    fecha_contrato_str=fecha_contrato,
                    competencia=competencia,
                )
                print(f"Empleado y usuario creados correctamente (ID Empleado: {nuevo_id}).")

            elif op == "4":
                empleados = service.listar_empleados(usuario)
                if not empleados:
                    print("No hay empleados para actualizar.")
                    continue
                for e in empleados:
                    print(f"  {e}")
                emp_id = _leer_entero("ID del empleado a actualizar: ", nombre_campo="ID de empleado")
                print("(Presione Enter en cualquier campo para mantener su valor actual)")
                nombre = _leer_texto("Nuevo nombre: ", permitir_vacio=True, max_len=80, nombre_campo="nombre")
                correo = _leer_texto("Nuevo correo: ", permitir_vacio=True, max_len=150, nombre_campo="correo")

                direccion_raw = _leer_texto(
                    "Nueva dirección ('-' para vaciar): ",
                    permitir_vacio=True,
                    max_len=200,
                    nombre_campo="dirección",
                )
                direccion = "" if direccion_raw == "-" else direccion_raw

                telefono_raw = _leer_texto(
                    "Nuevo teléfono ('-' para vaciar): ",
                    permitir_vacio=True,
                    max_len=30,
                    nombre_campo="teléfono",
                )
                telefono = "" if telefono_raw == "-" else telefono_raw

                fecha_contrato = _leer_fecha(
                    "Nueva fecha de contrato (AAAA-MM-DD): ",
                    permitir_vacio=True,
                    nombre_campo="fecha de contrato",
                )
                salario = _leer_float("Nuevo salario: ", permitir_vacio=True, minimo=0.0, nombre_campo="salario")

                comp_raw = _leer_texto(
                    "Nueva competencia ('-' para vaciar): ",
                    permitir_vacio=True,
                    max_len=120,
                    nombre_campo="competencia",
                )
                competencia = "" if comp_raw == "-" else comp_raw

                for d in service.listar_departamentos():
                    print(f"  [{d.id}] {d}")
                depto_txt = input("Nuevo ID Departamento ('-' para quitar, Enter para mantener): ").strip()
                quitar_depto = depto_txt == "-"
                depto_id = None
                if depto_txt and not quitar_depto:
                    try:
                        depto_id = int(depto_txt)
                    except ValueError as exc:
                        raise ValueError("El ID de departamento debe ser un entero positivo o '-'.") from exc
                    if depto_id < 1 or depto_id > MAX_INT_BD:
                        raise ValueError("El ID de departamento debe ser un entero positivo.")

                rol = _leer_texto(
                    "Nuevo rol (admin/empleado): ",
                    permitir_vacio=True,
                    max_len=20,
                    nombre_campo="rol",
                )
                actualizado = service.actualizar_empleado(
                    usuario_actual=usuario,
                    empleado_id=emp_id,
                    nombre=nombre,
                    correo=correo,
                    direccion=direccion,
                    telefono=telefono,
                    fecha_contrato_str=fecha_contrato,
                    salario=salario,
                    competencia=competencia,
                    departamento_id=depto_id,
                    quitar_departamento=quitar_depto,
                    rol=rol,
                )
                print("Empleado actualizado correctamente." if actualizado else "No se realizaron cambios.")

            elif op == "5":
                empleados = service.listar_empleados(usuario)
                if not empleados:
                    print("No hay empleados para eliminar.")
                    continue
                for e in empleados:
                    print(f"  {e}")
                emp_id = _leer_entero("ID del empleado a eliminar: ", nombre_campo="ID de empleado")
                if _confirmar(f"¿Confirma eliminar el empleado ID {emp_id} (y sus asignaciones/registros)?"):
                    if service.eliminar_empleado(usuario, emp_id):
                        print("Empleado eliminado correctamente.")
                    else:
                        print("No se encontró el empleado para eliminar.")

            elif op == "0":
                break
            else:
                print("Opción inválida.")
        except Exception as error:
            _manejar_error(error)


def _submenu_usuarios(usuario, service: EcoTechService) -> None:
    while True:
        print("\n--- GESTIÓN DE USUARIOS ---")
        print("1. Listar usuarios")
        print("2. Cambiar rol de usuario")
        print("3. Eliminar usuario")
        print("0. Volver")
        op = input("Seleccione una opción: ").strip()

        try:
            if op == "1":
                usuarios = service.listar_usuarios(usuario)
                if not usuarios:
                    print("No hay usuarios registrados.")
                for u in usuarios:
                    emp_txt = f" | Empleado ID: {u.empleado_id}" if u.empleado_id else " | Sin empleado"
                    print(f"  {u}{emp_txt}")

            elif op == "2":
                usuarios = service.listar_usuarios(usuario)
                if not usuarios:
                    print("No hay usuarios registrados.")
                    continue
                for u in usuarios:
                    print(f"  {u}")
                usr_id = _leer_entero("ID del usuario: ", nombre_campo="ID de usuario")
                nuevo_rol = _leer_texto("Nuevo rol (admin/empleado): ", max_len=20, nombre_campo="rol")
                if service.cambiar_rol_usuario(usuario, usr_id, nuevo_rol):
                    print("Rol actualizado correctamente (y sincronizado con empleado si aplica).")
                else:
                    print("No se realizaron cambios.")

            elif op == "3":
                usuarios = service.listar_usuarios(usuario)
                if not usuarios:
                    print("No hay usuarios registrados.")
                    continue
                for u in usuarios:
                    print(f"  {u}")
                usr_id = _leer_entero("ID del usuario a eliminar: ", nombre_campo="ID de usuario")
                if _confirmar(f"¿Confirma eliminar el usuario ID {usr_id}?"):
                    if service.eliminar_usuario(usuario, usr_id):
                        print("Usuario eliminado correctamente.")
                    else:
                        print("No se encontró el usuario para eliminar.")

            elif op == "0":
                break
            else:
                print("Opción inválida.")
        except Exception as error:
            _manejar_error(error)


def _submenu_proyectos(usuario, service: EcoTechService) -> None:
    while True:
        print("\n--- GESTIÓN DE PROYECTOS Y ASIGNACIONES ---")
        print("1. Listar proyectos")
        print("2. Crear proyecto")
        print("3. Actualizar proyecto")
        print("4. Asignar empleado a proyecto")
        print("5. Cerrar proyecto")
        print("6. Ver resumen de horas aprobadas de un proyecto")
        print("7. Eliminar proyecto")
        print("0. Volver")
        op = input("Seleccione una opción: ").strip()

        try:
            if op == "1":
                proyectos = service.listar_proyectos(usuario)
                if not proyectos:
                    print("No hay proyectos registrados.")
                for p in proyectos:
                    _imprimir_proyecto(p)

            elif op == "2":
                nombre = _leer_texto("Nombre: ", max_len=120, nombre_campo="nombre")
                descripcion = _leer_texto(
                    "Descripción (opcional): ",
                    permitir_vacio=True,
                    max_len=500,
                    nombre_campo="descripción",
                ) or ""
                ubicacion = _leer_texto(
                    "Ubicación/Ciudad (opcional): ",
                    permitir_vacio=True,
                    max_len=100,
                    nombre_campo="ubicación",
                ) or ""
                pais = _leer_texto(
                    "País (opcional): ",
                    permitir_vacio=True,
                    max_len=100,
                    nombre_campo="país",
                ) or ""
                fecha_inicio = _leer_fecha(
                    "Fecha de inicio AAAA-MM-DD (Enter = hoy): ",
                    permitir_vacio=True,
                    nombre_campo="fecha de inicio",
                )
                nuevo_id = service.crear_proyecto(
                    usuario,
                    nombre=nombre,
                    descripcion=descripcion,
                    ubicacion=ubicacion,
                    pais=pais,
                    fecha_inicio_str=fecha_inicio,
                )
                print(f"Proyecto creado correctamente (ID: {nuevo_id}).")

            elif op == "3":
                proyectos = service.listar_proyectos(usuario)
                if not proyectos:
                    print("No hay proyectos para actualizar.")
                    continue
                for p in proyectos:
                    _imprimir_proyecto(p)
                proy_id = _leer_entero("ID del proyecto a actualizar: ", nombre_campo="ID de proyecto")
                print("(Presione Enter en cualquier campo para mantener su valor actual)")
                nombre = _leer_texto("Nuevo nombre: ", permitir_vacio=True, max_len=120, nombre_campo="nombre")
                descripcion = _leer_texto(
                    "Nueva descripción: ",
                    permitir_vacio=True,
                    max_len=500,
                    nombre_campo="descripción",
                )
                ubicacion = _leer_texto(
                    "Nueva ubicación/ciudad: ",
                    permitir_vacio=True,
                    max_len=100,
                    nombre_campo="ubicación",
                )
                pais = _leer_texto("Nuevo país: ", permitir_vacio=True, max_len=100, nombre_campo="país")
                fecha_inicio = _leer_fecha(
                    "Nueva fecha de inicio (AAAA-MM-DD): ",
                    permitir_vacio=True,
                    nombre_campo="fecha de inicio",
                )
                fecha_cierre = _leer_fecha(
                    "Nueva fecha de cierre (AAAA-MM-DD): ",
                    permitir_vacio=True,
                    nombre_campo="fecha de cierre",
                )

                actualizado = service.actualizar_proyecto(
                    usuario_actual=usuario,
                    proyecto_id=proy_id,
                    nombre=nombre,
                    descripcion=descripcion,
                    ubicacion=ubicacion,
                    pais=pais,
                    fecha_inicio_str=fecha_inicio,
                    fecha_cierre_str=fecha_cierre,
                )
                print("Proyecto actualizado correctamente." if actualizado else "No se realizaron cambios.")

            elif op == "4":
                empleados = service.listar_empleados(usuario)
                proyectos = service.listar_proyectos(usuario)
                if not empleados:
                    print("No hay empleados registrados para asignar.")
                    continue
                if not proyectos:
                    print("No hay proyectos registrados para asignar.")
                    continue
                print("Empleados:")
                for e in empleados:
                    print(f"  {e}")
                eid = _leer_entero("ID Empleado: ", nombre_campo="ID de empleado")
                print("Proyectos:")
                for p in proyectos:
                    _imprimir_proyecto(p)
                pid = _leer_entero("ID Proyecto: ", nombre_campo="ID de proyecto")
                if service.asignar_empleado_proyecto(usuario, eid, pid):
                    print("Empleado asignado al proyecto correctamente.")
                else:
                    print("El empleado ya estaba asignado a ese proyecto.")

            elif op == "5":
                proyectos = service.listar_proyectos(usuario)
                if not proyectos:
                    print("No hay proyectos registrados.")
                    continue
                for p in proyectos:
                    _imprimir_proyecto(p)
                pid = _leer_entero("ID del proyecto a cerrar: ", nombre_campo="ID de proyecto")
                fecha_cierre = _leer_fecha(
                    "Fecha de cierre AAAA-MM-DD (Enter = hoy): ",
                    permitir_vacio=True,
                    nombre_campo="fecha de cierre",
                )
                if _confirmar(f"¿Confirma cerrar el proyecto ID {pid}? Esta acción bloquea cambios futuros"):
                    service.cerrar_proyecto(usuario, pid, fecha_cierre_str=fecha_cierre)
                    print("Proyecto cerrado correctamente.")

            elif op == "6":
                proyectos = service.listar_proyectos(usuario)
                if not proyectos:
                    print("No hay proyectos registrados.")
                    continue
                for p in proyectos:
                    _imprimir_proyecto(p)
                pid = _leer_entero("ID del proyecto: ", nombre_campo="ID de proyecto")
                resumen = service.resumen_horas_proyecto(usuario, pid)
                print(f"\nResumen: {resumen['proyecto_nombre']} ({resumen['estado']})")
                if not resumen["horas_por_empleado"]:
                    print("  Sin horas aprobadas registradas.")
                else:
                    for emp_nom, hrs in resumen["horas_por_empleado"].items():
                        print(f"  - {emp_nom}: {hrs} hrs aprobadas")
                print(f"  TOTAL APROBADO: {resumen['total_aprobado']} hrs")

            elif op == "7":
                proyectos = service.listar_proyectos(usuario)
                if not proyectos:
                    print("No hay proyectos para eliminar.")
                    continue
                for p in proyectos:
                    _imprimir_proyecto(p)
                pid = _leer_entero("ID del proyecto a eliminar: ", nombre_campo="ID de proyecto")
                if _confirmar(f"¿Confirma eliminar el proyecto ID {pid} (y sus registros asociados)?"):
                    if service.eliminar_proyecto(usuario, pid):
                        print("Proyecto eliminado correctamente.")
                    else:
                        print("No se encontró el proyecto para eliminar.")

            elif op == "0":
                break
            else:
                print("Opción inválida.")
        except Exception as error:
            _manejar_error(error)


def _submenu_registros_admin(usuario, service: EcoTechService) -> None:
    while True:
        print("\n--- GESTIÓN Y REVISIÓN DE REGISTROS DE TIEMPO ---")
        print("1. Revisar registros pendientes (Aprobar / Rechazar)")
        print("2. Listar todos los registros de tiempo")
        print("3. Listar registros por proyecto")
        print("4. Eliminar un registro de tiempo (solo proyectos activos)")
        print("0. Volver")
        op = input("Seleccione una opción: ").strip()

        try:
            if op == "1":
                pendientes = service.listar_registros_pendientes(usuario)
                if not pendientes:
                    print("No hay registros pendientes por revisar.")
                    continue
                for r in pendientes:
                    _imprimir_registro(r)
                rid = _leer_entero("ID del registro a revisar: ", nombre_campo="ID de registro")
                if not any(r.id_registro == rid for r in pendientes):
                    print("El ID ingresado no corresponde a un registro pendiente.")
                    continue
                accion = input("¿(A)probar o (R)echazar?: ").strip().upper()
                if accion == "A":
                    service.aprobar_registro(usuario, rid)
                    print("Registro aprobado correctamente.")
                elif accion == "R":
                    motivo = _leer_texto(
                        "Motivo obligatorio del rechazo: ",
                        max_len=300,
                        nombre_campo="motivo de rechazo",
                    )
                    service.rechazar_registro(usuario, rid, motivo)
                    print("Registro rechazado y motivo guardado.")
                else:
                    print("Acción no válida. Ingrese 'A' o 'R'.")

            elif op == "2":
                regs = service.listar_todos_los_registros(usuario)
                if not regs:
                    print("No hay registros de tiempo en el sistema.")
                for r in regs:
                    _imprimir_registro(r)

            elif op == "3":
                proyectos = service.listar_proyectos(usuario)
                if not proyectos:
                    print("No hay proyectos registrados.")
                    continue
                for p in proyectos:
                    _imprimir_proyecto(p)
                pid = _leer_entero("ID del proyecto: ", nombre_campo="ID de proyecto")
                regs = service.listar_registros_por_proyecto(usuario, pid)
                if not regs:
                    print("Este proyecto no tiene registros de tiempo.")
                for r in regs:
                    _imprimir_registro(r)

            elif op == "4":
                regs = service.listar_todos_los_registros(usuario)
                if not regs:
                    print("No hay registros para eliminar.")
                    continue
                for r in regs:
                    _imprimir_registro(r)
                rid = _leer_entero("ID del registro a eliminar: ", nombre_campo="ID de registro")
                if _confirmar(f"¿Confirma eliminar el registro ID {rid}?"):
                    if service.eliminar_registro(usuario, rid):
                        print("Registro eliminado correctamente.")
                    else:
                        print("No se encontró el registro.")

            elif op == "0":
                break
            else:
                print("Opción inválida.")
        except Exception as error:
            _manejar_error(error)


# --- Menús principales ---

def menu_admin(usuario, service: EcoTechService) -> None:
    while True:
        print(f"\n=== MENÚ ADMINISTRADOR ({usuario.username}) ===")
        print("1. Gestión de Departamentos (CRUD)")
        print("2. Gestión de Empleados (CRUD)")
        print("3. Gestión de Usuarios (Roles / Eliminar)")
        print("4. Gestión de Proyectos y Asignaciones (CRUD / Cierre / Resumen)")
        print("5. Gestión y Revisión de Registros de Tiempo")
        print("6. Consultar API de Clima")
        print("7. Consultar Indicadores Económicos (UF / Dólar / Euro)")
        print("0. Cerrar sesión")
        op = input("Seleccione una opción: ").strip()

        try:
            if op == "1":
                _submenu_departamentos(usuario, service)
            elif op == "2":
                _submenu_empleados(usuario, service)
            elif op == "3":
                _submenu_usuarios(usuario, service)
            elif op == "4":
                _submenu_proyectos(usuario, service)
            elif op == "5":
                _submenu_registros_admin(usuario, service)
            elif op == "6":
                _opcion_consultar_clima()
            elif op == "7":
                _opcion_consultar_indicadores()
            elif op == "0":
                print("Sesión cerrada.")
                break
            else:
                print("Opción inválida.")
        except Exception as error:
            _manejar_error(error)


def menu_empleado(usuario, service: EcoTechService) -> None:
    while True:
        print(f"\n=== MENÚ EMPLEADO ({usuario.username}) ===")
        print("1. Ver mi perfil personal")
        print("2. Ver mis proyectos asignados")
        print("3. Ver mis registros de tiempo y motivos de rechazo")
        print("4. Registrar nuevas horas (estado: pendiente)")
        print("5. Corregir y reenviar un registro rechazado")
        print("6. Eliminar un registro propio (pendiente o rechazado)")
        print("7. Consultar API de Clima")
        print("8. Consultar Indicadores Económicos (UF / Dólar / Euro)")
        print("0. Cerrar sesión")
        op = input("Seleccione una opción: ").strip()

        try:
            if op == "1":
                perfil = service.consultar_mi_perfil(usuario)
                print("\nMi perfil:")
                for k, v in perfil.items():
                    print(f"  - {k}: {v if v is not None else 'No registrado'}")

            elif op == "2":
                proyectos = service.listar_proyectos(usuario)
                if not proyectos:
                    print("No tienes proyectos asignados.")
                for p in proyectos:
                    _imprimir_proyecto(p)

            elif op == "3":
                regs = service.listar_mis_registros(usuario)
                if not regs:
                    print("No tienes registros de tiempo aún.")
                for r in regs:
                    _imprimir_registro(r, incluir_empleado=False)

            elif op == "4":
                proyectos = service.listar_proyectos(usuario)
                if not proyectos:
                    print("No tienes proyectos asignados para registrar horas.")
                    continue
                for p in proyectos:
                    _imprimir_proyecto(p)
                pid = _leer_entero("ID Proyecto: ", nombre_campo="ID de proyecto")
                proy_sel = next((p for p in proyectos if p.id == pid), None)
                if proy_sel is None:
                    print("Aviso: No estás asignado a ese proyecto.")
                    continue
                if proy_sel.esta_cerrado:
                    print("Aviso: Ese proyecto está cerrado y no admite nuevos registros de horas.")
                    continue
                rango = f"desde {proy_sel.fecha_inicio}"
                if proy_sel.fecha_cierre:
                    rango += f" hasta {proy_sel.fecha_cierre}"
                fecha_str = _leer_fecha(
                    f"Fecha AAAA-MM-DD (válida {rango}): ",
                    nombre_campo="fecha",
                )
                horas = _leer_float(
                    "Horas trabajadas (> 0 y <= 24): ",
                    minimo=0.01,
                    maximo=24.0,
                    nombre_campo="horas",
                )
                desc = _leer_texto(
                    "Descripción de la tarea (opcional): ",
                    permitir_vacio=True,
                    max_len=500,
                    nombre_campo="descripción",
                ) or ""
                rid = service.registrar_horas(usuario, pid, fecha_str, horas, desc)
                print(f"Registro creado con ID {rid} en estado 'pendiente'.")

            elif op == "5":
                regs = service.listar_mis_registros(usuario)
                rechazados = [r for r in regs if r.estado == "rechazado"]
                if not rechazados:
                    print("No tienes registros rechazados para corregir.")
                    continue
                for r in rechazados:
                    _imprimir_registro(r, incluir_empleado=False)
                rid = _leer_entero("ID del registro a corregir: ", nombre_campo="ID de registro")
                reg_sel = next((r for r in rechazados if r.id_registro == rid), None)
                if reg_sel is None:
                    print("Aviso: El ID no corresponde a un registro rechazado propio.")
                    continue
                if reg_sel.proyecto.esta_cerrado:
                    print("Aviso: El proyecto está cerrado y no permite correcciones.")
                    continue
                horas = _leer_float(
                    "Nuevas horas (> 0 y <= 24, Enter para mantener): ",
                    permitir_vacio=True,
                    minimo=0.01,
                    maximo=24.0,
                    nombre_campo="horas",
                )
                fecha_txt = _leer_fecha(
                    f"Nueva fecha AAAA-MM-DD (desde {reg_sel.proyecto.fecha_inicio}, Enter para mantener): ",
                    permitir_vacio=True,
                    nombre_campo="fecha",
                )
                desc_txt = _leer_texto(
                    "Nueva descripción (Enter para mantener): ",
                    permitir_vacio=True,
                    max_len=500,
                    nombre_campo="descripción",
                )
                service.corregir_y_reenviar_registro(
                    usuario,
                    rid,
                    horas=horas,
                    fecha_str=fecha_txt,
                    descripcion=desc_txt,
                )
                print("Registro corregido y reenviado a estado 'pendiente'.")

            elif op == "6":
                regs = service.listar_mis_registros(usuario)
                eliminables = [r for r in regs if r.estado != "aprobado" and not r.proyecto.esta_cerrado]
                if not eliminables:
                    print("No tienes registros eliminables (pendientes o rechazados en proyectos activos).")
                    continue
                for r in eliminables:
                    _imprimir_registro(r, incluir_empleado=False)
                rid = _leer_entero("ID del registro a eliminar: ", nombre_campo="ID de registro")
                if not any(r.id_registro == rid for r in eliminables):
                    print("Aviso: Solo puedes eliminar registros propios pendientes o rechazados en proyectos activos.")
                    continue
                if _confirmar(f"¿Confirma eliminar el registro ID {rid}?"):
                    if service.eliminar_registro(usuario, rid):
                        print("Registro eliminado correctamente.")
                    else:
                        print("No se encontró el registro.")

            elif op == "7":
                _opcion_consultar_clima()

            elif op == "8":
                _opcion_consultar_indicadores()

            elif op == "0":
                print("Sesión cerrada.")
                break
            else:
                print("Opción inválida.")
        except Exception as error:
            _manejar_error(error)