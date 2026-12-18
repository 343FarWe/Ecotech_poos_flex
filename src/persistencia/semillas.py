# src/persistencia/semillas.py
import os
import sys
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parent.parent
if str(SRC_DIR) not in sys.path:
    sys.path.append(str(SRC_DIR))

from dominio.usuario import Usuario
from persistencia.conexion import abrir_conexion, obtener_placeholder

DEPARTAMENTOS_SEMILLA = [
    ("Energía Solar", "ES01", "admin@ecotech.cl"),
    ("Operaciones", "OP01", "ana.perez@ecotech.cl"),
]

EMPLEADOS_SEMILLA = [
    ("Javier Admin", "admin@ecotech.cl", "Av. Central 100", "911111111", "2024-01-10", 2500000.0, "Gestión", "ES01", "admin"),
    ("Ana Pérez", "ana.perez@ecotech.cl", "Calle Norte 45", "922222222", "2024-03-15", 1400000.0, "Instalación", "OP01", "empleado"),
    ("Luis Soto", "luis.soto@ecotech.cl", "Calle Sur 88", "933333333", "2024-05-20", 1350000.0, "Mantención", "ES01", "empleado"),
]

PROYECTO_SEMILLA = (
    "Planta Solar Norte",
    "Instalación de paneles fotovoltaicos",
    "2025-01-15",
    "activo",
    "Antofagasta",
    "Chile",
)


def obtener_clave_env(variable: str) -> str:
    clave = os.getenv(variable, "")
    if not clave:
        raise ValueError(
            f"Falta la variable {variable} en tu archivo .env local."
        )
    return Usuario.validar_password_plano(clave)


def buscar_id_departamento(cursor, codigo: str) -> int | None:
    p = obtener_placeholder()
    cursor.execute(f"SELECT id FROM departamento WHERE codigo = {p}", (codigo,))
    fila = cursor.fetchone()
    return fila["id"] if fila else None


def buscar_id_empleado(cursor, correo: str) -> int | None:
    p = obtener_placeholder()
    cursor.execute(f"SELECT id FROM empleado WHERE correo = {p}", (correo,))
    fila = cursor.fetchone()
    return fila["id"] if fila else None


def buscar_id_usuario(cursor, username: str) -> int | None:
    p = obtener_placeholder()
    cursor.execute(f"SELECT id FROM usuario WHERE username = {p}", (username,))
    fila = cursor.fetchone()
    return fila["id"] if fila else None


def buscar_id_proyecto(cursor, nombre: str) -> int | None:
    p = obtener_placeholder()
    cursor.execute(f"SELECT id FROM proyecto WHERE nombre = {p}", (nombre,))
    fila = cursor.fetchone()
    return fila["id"] if fila else None


def cargar_semillas() -> dict:
    """Inserta solo los datos demo faltantes sin duplicar ni borrar registros existentes."""
    conexion = None
    cursor = None
    p = obtener_placeholder()
    resumen = {
        "departamentos": 0,
        "empleados": 0,
        "usuarios": 0,
        "proyectos": 0,
        "asignaciones": 0,
    }

    try:
        conexion = abrir_conexion()
        cursor = conexion.cursor()

        # 1. Departamentos (sin asumir IDs fijos)
        ids_depto = {}
        for nombre, codigo, _ in DEPARTAMENTOS_SEMILLA:
            depto_id = buscar_id_departamento(cursor, codigo)
            if depto_id is None:
                cursor.execute(
                    f"INSERT INTO departamento (nombre, codigo) VALUES ({p}, {p})",
                    (nombre, codigo),
                )
                depto_id = cursor.lastrowid
                resumen["departamentos"] += 1
            ids_depto[codigo] = depto_id

        # 2. Empleados
        ids_emp = {}
        for nombre, correo, direccion, telefono, fecha_c, salario, comp, cod_depto, rol in EMPLEADOS_SEMILLA:
            emp_id = buscar_id_empleado(cursor, correo)
            if emp_id is None:
                cursor.execute(
                    f"""INSERT INTO empleado
                        (nombre, correo, direccion, telefono, fecha_contrato, salario, competencia, departamento_id, rol)
                        VALUES ({p}, {p}, {p}, {p}, {p}, {p}, {p}, {p}, {p})""",
                    (nombre, correo, direccion, telefono, fecha_c, salario, comp, ids_depto[cod_depto], rol),
                )
                emp_id = cursor.lastrowid
                resumen["empleados"] += 1
            ids_emp[correo] = emp_id

        # 3. Vincular gerente_id en departamentos (solo si aún no tiene gerente asignado)
        for _, codigo, correo_gerente in DEPARTAMENTOS_SEMILLA:
            gerente_id = ids_emp.get(correo_gerente)
            if gerente_id is not None:
                cursor.execute(
                    f"UPDATE departamento SET gerente_id = {p} WHERE id = {p} AND gerente_id IS NULL",
                    (gerente_id, ids_depto[codigo]),
                )

        # 4. Cuentas de acceso (solo pide la clave de .env si la cuenta aún no existe)
        cuentas = [
            ("admin", "ADMIN_PASSWORD", "admin", ids_emp["admin@ecotech.cl"]),
            ("anaperez", "DEMO_EMPLEADO_PASSWORD", "empleado", ids_emp["ana.perez@ecotech.cl"]),
            ("luissoto", "DEMO_EMPLEADO_PASSWORD", "empleado", ids_emp["luis.soto@ecotech.cl"]),
        ]
        for username, var_env, rol, emp_id in cuentas:
            if buscar_id_usuario(cursor, username) is None:
                clave = obtener_clave_env(var_env)
                password_hash = Usuario.generar_hash_password(clave)
                cursor.execute(
                    f"""INSERT INTO usuario (username, password_hash, rol, empleado_id, activo)
                        VALUES ({p}, {p}, {p}, {p}, {p})""",
                    (username, password_hash, rol, emp_id, 1),
                )
                resumen["usuarios"] += 1

        # 5. Proyecto inicial y asignaciones
        proy_id = buscar_id_proyecto(cursor, PROYECTO_SEMILLA[0])
        if proy_id is None:
            cursor.execute(
                f"""INSERT INTO proyecto (nombre, descripcion, fecha_inicio, estado, ubicacion, pais)
                    VALUES ({p}, {p}, {p}, {p}, {p}, {p})""",
                PROYECTO_SEMILLA,
            )
            proy_id = cursor.lastrowid
            resumen["proyectos"] += 1

        for correo in ("ana.perez@ecotech.cl", "luis.soto@ecotech.cl"):
            emp_id = ids_emp[correo]
            cursor.execute(
                f"SELECT 1 AS ok FROM empleado_proyecto WHERE empleado_id = {p} AND proyecto_id = {p}",
                (emp_id, proy_id),
            )
            if cursor.fetchone() is None:
                cursor.execute(
                    f"INSERT INTO empleado_proyecto (empleado_id, proyecto_id) VALUES ({p}, {p})",
                    (emp_id, proy_id),
                )
                resumen["asignaciones"] += 1

        conexion.commit()
        return resumen
    except Exception:
        if conexion:
            conexion.rollback()
        raise
    finally:
        if cursor:
            cursor.close()
        if conexion:
            conexion.close()


if __name__ == "__main__":
    from persistencia.crear_bd import crear_tablas

    if crear_tablas():
        print("Semillas cargadas:", cargar_semillas())