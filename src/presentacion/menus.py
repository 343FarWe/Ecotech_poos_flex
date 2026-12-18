# src/presentacion/menus.py
from getpass import getpass
from servicios.auth_service import AuthService
from servicios.ecotech_service import EcoTechService
from servicios.api_externa_service import ApiExternaService


# --- Utilidades de entrada y visualización ---

def _leer_entero(mensaje: str, permitir_vacio: bool = False) -> int | None:
    texto = input(mensaje).strip()
    if permitir_vacio and not texto:
        return None
    try:
        return int(texto)
    except ValueError as exc:
        raise ValueError("Debe ingresar un número entero válido.") from exc


def _leer_float(mensaje: str, permitir_vacio: bool = False) -> float | None:
    texto = input(mensaje).strip().replace(",", ".")
    if permitir_vacio and not texto:
        return None
    try:
        return float(texto)
    except ValueError as exc:
        raise ValueError("Debe ingresar un valor numérico válido.") from exc


def _confirmar(mensaje: str) -> bool:
    return input(f"{mensaje} (s/n): ").strip().lower() == "s"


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
    ciudad = input("Ciudad a consultar (ej. La Serena, Santiago, Antofagasta): ").strip()
    lat = None
    lon = None
    if _confirmar("¿Desea ingresar coordenadas manuales (lat/lon)?"):
        lat = _leer_float("Latitud (-90 a 90): ")
        lon = _leer_float("Longitud (-180 a 180): ")
    res = ApiExternaService.consultar_clima(ciudad, latitud=lat, longitud=lon)
    _imprimir_clima(res)


def _opcion_consultar_indicadores() -> None:
    res = ApiExternaService.consultar_indicadores()
    _imprimir_indicadores(res)


# --- Autenticación ---

def solicitar_login(auth_service: AuthService):
    print("\n==================================")
    print("   BIENVENIDO A ECOTECH SOLUTIONS ")
    print("==================================")
    username = input("Usuario: ").strip()
    password = getpass("Contraseña: ")
    return auth_service.iniciar_sesion(username, password)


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
                nombre = input("Nombre: ").strip()
                codigo = input("Código: ").strip()
                nuevo_id = service.crear_departamento(usuario, nombre, codigo)
                print(f"Departamento creado correctamente (ID: {nuevo_id}).")

            elif op == "3":
                deptos = service.listar_departamentos()
                if not deptos:
                    print("No hay departamentos para actualizar.")
                    continue
                for d in deptos:
                    print(f"  [{d.id}] {d}")
                depto_id = _leer_entero("ID del departamento a actualizar: ")
                nombre = input("Nuevo nombre (Enter para mantener): ").strip() or None
                codigo = input("Nuevo código (Enter para mantener): ").strip() or None
                if service.actualizar_departamento(usuario, depto_id, nombre=nombre, codigo=codigo):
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
                depto_id = _leer_entero("ID del departamento a eliminar: ")
                if _confirmar(f"¿Confirma eliminar el departamento ID {depto_id}?"):
                    if service.eliminar_departamento(usuario, depto_id):
                        print("Departamento eliminado correctamente.")
                    else:
                        print("No se encontró el departamento para eliminar.")

            elif op == "0":
                break
            else:
                print("Opción inválida.")
        except (ValueError, PermissionError, RuntimeError) as error:
            print(f"Aviso: {error}")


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
                emp_id = _leer_entero("ID del empleado: ")
                emp = service.obtener_empleado(usuario, emp_id)
                print("\nDetalle del empleado:")
                for k, v in emp.consultar_perfil().items():
                    print(f"  - {k}: {v if v is not None else 'No registrado'}")

            elif op == "3":
                nombre = input("Nombre: ").strip()
                correo = input("Correo: ").strip()
                username = input("Usuario login (mín. 3 caracteres, sin espacios): ").strip()
                clave = getpass("Contraseña inicial (mín. 6 caracteres): ")
                salario = _leer_float("Salario [0]: ", permitir_vacio=True)
                salario = 0.0 if salario is None else salario
                direccion = input("Dirección (opcional): ").strip() or None
                telefono = input("Teléfono (opcional): ").strip() or None
                fecha_contrato = input("Fecha de contrato AAAA-MM-DD (opcional): ").strip() or None
                competencia = input("Competencia / especialidad (opcional): ").strip() or None

                deptos = service.listar_departamentos()
                if deptos:
                    print("Departamentos disponibles:")
                    for d in deptos:
                        print(f"  [{d.id}] {d}")
                depto_id = _leer_entero("ID Departamento (Enter para omitir): ", permitir_vacio=True)
                rol = input("Rol (admin/empleado) [empleado]: ").strip() or "empleado"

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
                for e in service.listar_empleados(usuario):
                    print(f"  {e}")
                emp_id = _leer_entero("ID del empleado a actualizar: ")
                print("(Presione Enter en cualquier campo para mantener su valor actual)")
                nombre = input("Nuevo nombre: ").strip() or None
                correo = input("Nuevo correo: ").strip() or None
                direccion_raw = input("Nueva dirección ('-' para vaciar): ")
                direccion = "" if direccion_raw.strip() == "-" else (direccion_raw.strip() or None)
                telefono_raw = input("Nuevo teléfono ('-' para vaciar): ")
                telefono = "" if telefono_raw.strip() == "-" else (telefono_raw.strip() or None)
                fecha_contrato = input("Nueva fecha de contrato (AAAA-MM-DD): ").strip() or None
                salario = _leer_float("Nuevo salario: ", permitir_vacio=True)
                comp_raw = input("Nueva competencia ('-' para vaciar): ")
                competencia = "" if comp_raw.strip() == "-" else (comp_raw.strip() or None)

                for d in service.listar_departamentos():
                    print(f"  [{d.id}] {d}")
                depto_txt = input("Nuevo ID Departamento ('-' para quitar, Enter para mantener): ").strip()
                quitar_depto = depto_txt == "-"
                depto_id = None
                if depto_txt and not quitar_depto:
                    try:
                        depto_id = int(depto_txt)
                    except ValueError as exc:
                        raise ValueError("El ID de departamento debe ser un número entero o '-'.") from exc

                rol = input("Nuevo rol (admin/empleado): ").strip() or None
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
                for e in service.listar_empleados(usuario):
                    print(f"  {e}")
                emp_id = _leer_entero("ID del empleado a eliminar: ")
                if _confirmar(f"¿Confirma eliminar el empleado ID {emp_id} (y sus asignaciones/registros)?"):
                    if service.eliminar_empleado(usuario, emp_id):
                        print("Empleado eliminado correctamente.")
                    else:
                        print("No se encontró el empleado para eliminar.")

            elif op == "0":
                break
            else:
                print("Opción inválida.")
        except (ValueError, PermissionError, RuntimeError) as error:
            print(f"Aviso: {error}")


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
                for u in service.listar_usuarios(usuario):
                    print(f"  {u}")
                usr_id = _leer_entero("ID del usuario: ")
                nuevo_rol = input("Nuevo rol (admin/empleado): ").strip()
                if service.cambiar_rol_usuario(usuario, usr_id, nuevo_rol):
                    print("Rol actualizado correctamente (y sincronizado con empleado si aplica).")
                else:
                    print("No se realizaron cambios.")

            elif op == "3":
                for u in service.listar_usuarios(usuario):
                    print(f"  {u}")
                usr_id = _leer_entero("ID del usuario a eliminar: ")
                if _confirmar(f"¿Confirma eliminar el usuario ID {usr_id}?"):
                    if service.eliminar_usuario(usuario, usr_id):
                        print("Usuario eliminado correctamente.")
                    else:
                        print("No se encontró el usuario para eliminar.")

            elif op == "0":
                break
            else:
                print("Opción inválida.")
        except (ValueError, PermissionError, RuntimeError) as error:
            print(f"Aviso: {error}")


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
                    cierre = f" | Cierre: {p.fecha_cierre}" if p.fecha_cierre else ""
                    ubic = f" | {p.ubicacion}, {p.pais}" if p.ubicacion or p.pais else ""
                    print(f"  {p}{cierre}{ubic}")

            elif op == "2":
                nombre = input("Nombre: ").strip()
                descripcion = input("Descripción: ").strip()
                ubicacion = input("Ubicación/Ciudad (opcional): ").strip()
                pais = input("País (opcional): ").strip()
                fecha_inicio = input("Fecha de inicio AAAA-MM-DD (Enter = hoy): ").strip() or None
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
                    print(f"  {p}")
                proy_id = _leer_entero("ID del proyecto a actualizar: ")
                print("(Presione Enter en cualquier campo para mantener su valor actual)")
                nombre = input("Nuevo nombre: ").strip() or None
                desc_raw = input("Nueva descripción: ")
                descripcion = desc_raw if desc_raw.strip() else None
                ubic_raw = input("Nueva ubicación/ciudad: ")
                ubicacion = ubic_raw if ubic_raw.strip() else None
                pais_raw = input("Nuevo país: ")
                pais = pais_raw if pais_raw.strip() else None
                fecha_inicio = input("Nueva fecha de inicio (AAAA-MM-DD): ").strip() or None
                fecha_cierre = input("Nueva fecha de cierre (AAAA-MM-DD): ").strip() or None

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
                print("Empleados:")
                for e in service.listar_empleados(usuario):
                    print(f"  {e}")
                eid = _leer_entero("ID Empleado: ")
                print("Proyectos:")
                for p in service.listar_proyectos(usuario):
                    print(f"  {p}")
                pid = _leer_entero("ID Proyecto: ")
                service.asignar_empleado_proyecto(usuario, eid, pid)
                print("Empleado asignado al proyecto.")

            elif op == "5":
                proyectos = service.listar_proyectos(usuario)
                if not proyectos:
                    print("No hay proyectos registrados.")
                    continue
                for p in proyectos:
                    print(f"  {p}")
                pid = _leer_entero("ID del proyecto a cerrar: ")
                fecha_cierre = input("Fecha de cierre AAAA-MM-DD (Enter = hoy): ").strip() or None
                if _confirmar(f"¿Confirma cerrar el proyecto ID {pid}? Esta acción bloquea cambios futuros"):
                    service.cerrar_proyecto(usuario, pid, fecha_cierre_str=fecha_cierre)
                    print("Proyecto cerrado correctamente.")

            elif op == "6":
                proyectos = service.listar_proyectos(usuario)
                if not proyectos:
                    print("No hay proyectos registrados.")
                    continue
                for p in proyectos:
                    print(f"  {p}")
                pid = _leer_entero("ID del proyecto: ")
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
                    print(f"  {p}")
                pid = _leer_entero("ID del proyecto a eliminar: ")
                if _confirmar(f"¿Confirma eliminar el proyecto ID {pid} (y sus registros asociados)?"):
                    if service.eliminar_proyecto(usuario, pid):
                        print("Proyecto eliminado correctamente.")
                    else:
                        print("No se encontró el proyecto para eliminar.")

            elif op == "0":
                break
            else:
                print("Opción inválida.")
        except (ValueError, PermissionError, RuntimeError) as error:
            print(f"Aviso: {error}")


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
                rid = _leer_entero("ID del registro a revisar: ")
                accion = input("¿(A)probar o (R)echazar?: ").strip().upper()
                if accion == "A":
                    service.aprobar_registro(usuario, rid)
                    print("Registro aprobado correctamente.")
                elif accion == "R":
                    motivo = input("Motivo obligatorio del rechazo: ").strip()
                    service.rechazar_registro(usuario, rid, motivo)
                    print("Registro rechazado y motivo guardado.")
                else:
                    print("Acción no válida.")

            elif op == "2":
                regs = service.listar_todos_los_registros(usuario)
                if not regs:
                    print("No hay registros de tiempo en el sistema.")
                for r in regs:
                    _imprimir_registro(r)

            elif op == "3":
                for p in service.listar_proyectos(usuario):
                    print(f"  {p}")
                pid = _leer_entero("ID del proyecto: ")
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
                rid = _leer_entero("ID del registro a eliminar: ")
                if _confirmar(f"¿Confirma eliminar el registro ID {rid}?"):
                    if service.eliminar_registro(usuario, rid):
                        print("Registro eliminado correctamente.")
                    else:
                        print("No se encontró el registro.")

            elif op == "0":
                break
            else:
                print("Opción inválida.")
        except (ValueError, PermissionError, RuntimeError) as error:
            print(f"Aviso: {error}")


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
        except (ValueError, PermissionError, RuntimeError) as error:
            print(f"Aviso: {error}")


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
                    print(f"  {p}")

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
                    print(f"  {p}")
                pid = _leer_entero("ID Proyecto: ")
                fecha_str = input("Fecha (AAAA-MM-DD): ").strip()
                horas = _leer_float("Horas trabajadas (> 0 y <= 24): ")
                desc = input("Descripción: ").strip()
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
                rid = _leer_entero("ID del registro a corregir: ")
                horas = _leer_float("Nuevas horas (Enter para mantener): ", permitir_vacio=True)
                fecha_txt = input("Nueva fecha AAAA-MM-DD (Enter para mantener): ").strip() or None
                desc_txt = input("Nueva descripción (Enter para mantener): ").strip() or None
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
                rid = _leer_entero("ID del registro a eliminar: ")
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
        except (ValueError, PermissionError, RuntimeError) as error:
            print(f"Aviso: {error}")