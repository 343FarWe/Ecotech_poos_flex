# src/presentacion/menus.py
from getpass import getpass
from servicios.auth_service import AuthService
from servicios.ecotech_service import EcoTechService
from servicios.api_externa_service import ApiExternaService


def solicitar_login(auth_service: AuthService):
    print("\n==================================")
    print("   BIENVENIDO A ECOTECH SOLUTIONS ")
    print("==================================")
    username = input("Usuario: ").strip()
    password = getpass("Contraseña: ")
    return auth_service.iniciar_sesion(username, password)


def menu_admin(usuario, service: EcoTechService):
    while True:
        print(f"\n--- MENÚ ADMINISTRADOR ({usuario.username}) ---")
        print("1. Listar empleados")
        print("2. Crear empleado y su usuario")
        print("3. Listar / crear departamentos")
        print("4. Listar / crear proyectos")
        print("5. Asignar empleado a proyecto")
        print("6. Revisar registros pendientes (Aprobar / Rechazar)")
        print("7. Cerrar proyecto")
        print("8. Ver resumen de horas aprobadas de un proyecto")
        print("9. Consultar API de Clima")
        print("10. Consultar API de Dólar (CLP)")
        print("0. Cerrar sesión")
        op = input("Seleccione una opción: ").strip()

        try:
            if op == "1":
                for e in service.listar_empleados(usuario):
                    print(" -", e)

            elif op == "2":
                nombre = input("Nombre: ")
                correo = input("Correo: ")
                username = input("Usuario login: ")
                clave = getpass("Contraseña inicial (mín. 6 caracteres): ")
                salario = float(input("Salario: ") or "0")
                depto_id = input("ID Departamento (Enter para omitir): ").strip()
                depto_id = int(depto_id) if depto_id else None
                rol = input("Rol (admin/empleado) [empleado]: ").strip() or "empleado"
                nuevo_id = service.crear_empleado_con_usuario(usuario, nombre, correo, username, clave, salario, depto_id, rol)
                print(f"Empleado y usuario creados correctamente (ID Empleado: {nuevo_id}).")

            elif op == "3":
                for d in service.listar_departamentos():
                    print(f" [{d.id}] {d}")
                if input("¿Crear nuevo departamento? (s/n): ").lower() == "s":
                    n = input("Nombre: ")
                    c = input("Código: ")
                    service.crear_departamento(usuario, n, c)
                    print("Departamento creado.")

            elif op == "4":
                for p in service.listar_proyectos(usuario):
                    print(f" [{p.id}] {p}")
                if input("¿Crear nuevo proyecto? (s/n): ").lower() == "s":
                    n = input("Nombre: ")
                    d = input("Descripción: ")
                    u = input("Ubicación/Ciudad: ")
                    pa = input("País: ")
                    service.crear_proyecto(usuario, n, d, u, pa)
                    print("Proyecto creado.")

            elif op == "5":
                eid = int(input("ID Empleado: "))
                pid = int(input("ID Proyecto: "))
                service.asignar_empleado_proyecto(usuario, eid, pid)
                print("Empleado asignado al proyecto.")

            elif op == "6":
                pendientes = service.listar_registros_pendientes(usuario)
                if not pendientes:
                    print("No hay registros pendientes por revisar.")
                    continue
                for r in pendientes:
                    print(f" [ID {r.id_registro}] {r.empleado_nombre} | {r.proyecto.nombre} | {r}")
                rid = int(input("ID del registro a revisar: "))
                accion = input("¿(A)probar o (R)echazar?: ").strip().upper()
                if accion == "A":
                    service.aprobar_registro(usuario, rid)
                    print("Registro aprobado correctamente.")
                elif accion == "R":
                    motivo = input("Motivo obligatorio del rechazo: ")
                    service.rechazar_registro(usuario, rid, motivo)
                    print("Registro rechazado y motivo guardado.")
                else:
                    print("Acción no válida.")

            elif op == "7":
                for p in service.listar_proyectos(usuario):
                    print(f" [{p.id}] {p}")
                pid = int(input("ID del proyecto a cerrar: "))
                service.cerrar_proyecto(usuario, pid)
                print("Proyecto cerrado correctamente.")

            elif op == "8":
                for p in service.listar_proyectos(usuario):
                    print(f" [{p.id}] {p}")
                pid = int(input("ID del proyecto: "))
                resumen = service.resumen_horas_proyecto(usuario, pid)
                print(f"\nResumen: {resumen['proyecto_nombre']} ({resumen['estado']})")
                for emp_nom, hrs in resumen["horas_por_empleado"].items():
                    print(f"  - {emp_nom}: {hrs} hrs aprobadas")
                print(f"  TOTAL APROBADO: {resumen['total_aprobado']} hrs")

            elif op == "9":
                ciudad = input("Ciudad a consultar: ")
                res = ApiExternaService.consultar_clima(ciudad)
                if res["ok"]:
                    print(f"Clima en {res['ciudad']}: {res['temperatura_c']}°C, {res['estado']} (Humedad: {res['humedad']}%)")
                else:
                    print(res["mensaje"])

            elif op == "10":
                res = ApiExternaService.consultar_dolar_clp()
                if res["ok"]:
                    print(f"{res['moneda']}: ${res['valor']} ({res['fecha']})")
                else:
                    print(res["mensaje"])

            elif op == "0":
                print("Sesión cerrada.")
                break
            else:
                print("Opción inválida.")
        except (ValueError, PermissionError, RuntimeError) as error:
            print(f"Aviso: {error}")


def menu_empleado(usuario, service: EcoTechService):
    while True:
        print(f"\n--- MENÚ EMPLEADO ({usuario.username}) ---")
        print("1. Ver mi perfil personal")
        print("2. Ver mis proyectos asignados")
        print("3. Ver mis registros de tiempo y motivos de rechazo")
        print("4. Registrar nuevas horas (estado: pendiente)")
        print("5. Corregir y reenviar un registro rechazado")
        print("6. Consultar API de Clima")
        print("0. Cerrar sesión")
        op = input("Seleccione una opción: ").strip()

        try:
            if op == "1":
                perfil = service.consultar_mi_perfil(usuario)
                for k, v in perfil.items():
                    print(f" - {k}: {v}")

            elif op == "2":
                proyectos = service.listar_proyectos(usuario)
                if not proyectos:
                    print("No tienes proyectos asignados.")
                for p in proyectos:
                    print(f" [{p.id}] {p}")

            elif op == "3":
                regs = service.listar_mis_registros(usuario)
                if not regs:
                    print("No tienes registros de tiempo aún.")
                for r in regs:
                    print(f" [ID {r.id_registro}] {r.proyecto.nombre} ({r.proyecto.estado}) | {r}")

            elif op == "4":
                for p in service.listar_proyectos(usuario):
                    print(f" [{p.id}] {p}")
                pid = int(input("ID Proyecto: "))
                fecha_str = input("Fecha (AAAA-MM-DD): ").strip()
                horas = float(input("Horas trabajadas: "))
                desc = input("Descripción: ")
                rid = service.registrar_horas(usuario, pid, fecha_str, horas, desc)
                print(f"Registro creado con ID {rid} en estado 'pendiente'.")

            elif op == "5":
                regs = service.listar_mis_registros(usuario)
                rechazados = [r for r in regs if r.estado == "rechazado"]
                if not rechazados:
                    print("No tienes registros rechazados para corregir.")
                    continue
                for r in rechazados:
                    print(f" [ID {r.id_registro}] {r.proyecto.nombre} | {r}")
                rid = int(input("ID del registro a corregir: "))
                horas_txt = input("Nuevas horas (Enter para mantener): ").strip()
                fecha_txt = input("Nueva fecha AAAA-MM-DD (Enter para mantener): ").strip()
                desc_txt = input("Nueva descripción (Enter para mantener): ").strip()
                service.corregir_y_reenviar_registro(
                    usuario,
                    rid,
                    horas=float(horas_txt) if horas_txt else None,
                    fecha_str=fecha_txt if fecha_txt else None,
                    descripcion=desc_txt if desc_txt else None,
                )
                print("Registro corregido y reenviado a estado 'pendiente'.")

            elif op == "6":
                ciudad = input("Ciudad a consultar: ")
                res = ApiExternaService.consultar_clima(ciudad)
                if res["ok"]:
                    print(f"Clima en {res['ciudad']}: {res['temperatura_c']}°C, {res['estado']} (Humedad: {res['humedad']}%)")
                else:
                    print(res["mensaje"])

            elif op == "0":
                print("Sesión cerrada.")
                break
            else:
                print("Opción inválida.")
        except (ValueError, PermissionError, RuntimeError) as error:
            print(f"Aviso: {error}")