# src/persistencia/crear_bd.py
import sys
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parent.parent
if str(SRC_DIR) not in sys.path:
    sys.path.append(str(SRC_DIR))

from persistencia.conexion import abrir_conexion, obtener_motor, obtener_placeholder
from dominio.usuario import Usuario


def obtener_sentencias_sql(motor: str) -> list[str]:
    if motor == "sqlite":
        return [
            "PRAGMA foreign_keys = ON;",
            """
            CREATE TABLE IF NOT EXISTS departamento (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT NOT NULL UNIQUE,
                codigo TEXT NOT NULL UNIQUE
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS empleado (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT NOT NULL,
                correo TEXT NOT NULL UNIQUE,
                direccion TEXT,
                telefono TEXT,
                fecha_contrato TEXT,
                salario REAL NOT NULL DEFAULT 0,
                competencia TEXT,
                departamento_id INTEGER,
                rol TEXT NOT NULL DEFAULT 'empleado' CHECK (rol IN ('admin', 'empleado')),
                FOREIGN KEY (departamento_id) REFERENCES departamento(id) ON DELETE SET NULL
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS proyecto (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT NOT NULL UNIQUE,
                descripcion TEXT DEFAULT '',
                fecha_inicio TEXT NOT NULL,
                estado TEXT NOT NULL DEFAULT 'activo' CHECK (estado IN ('activo', 'cerrado')),
                ubicacion TEXT,
                pais TEXT,
                fecha_cierre TEXT
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS empleado_proyecto (
                empleado_id INTEGER NOT NULL,
                proyecto_id INTEGER NOT NULL,
                PRIMARY KEY (empleado_id, proyecto_id),
                FOREIGN KEY (empleado_id) REFERENCES empleado(id) ON DELETE CASCADE,
                FOREIGN KEY (proyecto_id) REFERENCES proyecto(id) ON DELETE CASCADE
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS registro_tiempo (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                empleado_id INTEGER NOT NULL,
                proyecto_id INTEGER NOT NULL,
                fecha TEXT NOT NULL,
                horas REAL NOT NULL CHECK (horas > 0 AND horas <= 24),
                descripcion TEXT DEFAULT '',
                estado TEXT NOT NULL DEFAULT 'pendiente' CHECK (estado IN ('pendiente', 'aprobado', 'rechazado')),
                motivo_rechazo TEXT,
                revisado_por TEXT,
                fecha_revision TEXT,
                FOREIGN KEY (empleado_id) REFERENCES empleado(id) ON DELETE CASCADE,
                FOREIGN KEY (proyecto_id) REFERENCES proyecto(id) ON DELETE CASCADE
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS usuario (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                rol TEXT NOT NULL DEFAULT 'empleado' CHECK (rol IN ('admin', 'empleado')),
                empleado_id INTEGER UNIQUE,
                activo INTEGER NOT NULL DEFAULT 1,
                FOREIGN KEY (empleado_id) REFERENCES empleado(id) ON DELETE SET NULL
            );
            """,
        ]

    # MySQL / MariaDB
    return [
        """
        CREATE TABLE IF NOT EXISTS departamento (
            id INT PRIMARY KEY AUTO_INCREMENT,
            nombre VARCHAR(80) NOT NULL UNIQUE,
            codigo VARCHAR(20) NOT NULL UNIQUE
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS empleado (
            id INT PRIMARY KEY AUTO_INCREMENT,
            nombre VARCHAR(80) NOT NULL,
            correo VARCHAR(150) NOT NULL UNIQUE,
            direccion VARCHAR(150),
            telefono VARCHAR(30),
            fecha_contrato DATE,
            salario DECIMAL(12, 2) NOT NULL DEFAULT 0,
            competencia VARCHAR(120),
            departamento_id INT,
            rol VARCHAR(20) NOT NULL DEFAULT 'empleado',
            CHECK (rol IN ('admin', 'empleado')),
            FOREIGN KEY (departamento_id) REFERENCES departamento(id) ON DELETE SET NULL
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS proyecto (
            id INT PRIMARY KEY AUTO_INCREMENT,
            nombre VARCHAR(120) NOT NULL UNIQUE,
            descripcion TEXT,
            fecha_inicio DATE NOT NULL,
            estado VARCHAR(20) NOT NULL DEFAULT 'activo',
            ubicacion VARCHAR(100),
            pais VARCHAR(80),
            fecha_cierre DATE,
            CHECK (estado IN ('activo', 'cerrado'))
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS empleado_proyecto (
            empleado_id INT NOT NULL,
            proyecto_id INT NOT NULL,
            PRIMARY KEY (empleado_id, proyecto_id),
            FOREIGN KEY (empleado_id) REFERENCES empleado(id) ON DELETE CASCADE,
            FOREIGN KEY (proyecto_id) REFERENCES proyecto(id) ON DELETE CASCADE
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS registro_tiempo (
            id INT PRIMARY KEY AUTO_INCREMENT,
            empleado_id INT NOT NULL,
            proyecto_id INT NOT NULL,
            fecha DATE NOT NULL,
            horas DECIMAL(5, 2) NOT NULL,
            descripcion VARCHAR(255) DEFAULT '',
            estado VARCHAR(20) NOT NULL DEFAULT 'pendiente',
            motivo_rechazo VARCHAR(255),
            revisado_por VARCHAR(80),
            fecha_revision DATE,
            CHECK (horas > 0 AND horas <= 24),
            CHECK (estado IN ('pendiente', 'aprobado', 'rechazado')),
            FOREIGN KEY (empleado_id) REFERENCES empleado(id) ON DELETE CASCADE,
            FOREIGN KEY (proyecto_id) REFERENCES proyecto(id) ON DELETE CASCADE
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS usuario (
            id INT PRIMARY KEY AUTO_INCREMENT,
            username VARCHAR(50) NOT NULL UNIQUE,
            password_hash VARCHAR(255) NOT NULL,
            rol VARCHAR(20) NOT NULL DEFAULT 'empleado',
            empleado_id INT UNIQUE,
            activo TINYINT(1) NOT NULL DEFAULT 1,
            CHECK (rol IN ('admin', 'empleado')),
            FOREIGN KEY (empleado_id) REFERENCES empleado(id) ON DELETE SET NULL
        );
        """,
    ]


def crear_tablas() -> bool:
    conexion = None
    cursor = None
    try:
        conexion = abrir_conexion()
        cursor = conexion.cursor()
        motor = obtener_motor()
        for sql in obtener_sentencias_sql(motor):
            cursor.execute(sql)
        conexion.commit()
        return True
    except Exception:
        if conexion:
            conexion.rollback()
        print("Error al inicializar las tablas de la base de datos. Verifique la configuración.")
        return False
    finally:
        if cursor:
            cursor.close()
        if conexion:
            conexion.close()


def cargar_datos_prueba() -> None:
    """Inserta 1 departamento, 1 admin, 2 empleados, 1 proyecto y asignaciones si la BD está vacía."""
    conexion = None
    cursor = None
    p = obtener_placeholder()
    try:
        conexion = abrir_conexion()
        cursor = conexion.cursor()

        cursor.execute("SELECT COUNT(*) AS total FROM usuario")
        fila_total = cursor.fetchone()
        if fila_total["total"] > 0:
            return  # Ya existen datos

        # 1. Departamento
        cursor.execute(
            f"INSERT INTO departamento (nombre, codigo) VALUES ({p}, {p})",
            ("Energía Solar", "ES01"),
        )
        depto_id = cursor.lastrowid

        # 2. Empleados (1 admin + 2 empleados ficticios)
        empleados = [
            ("Javier Admin", "admin@ecotech.cl", "Av. Central 100", "911111111", "2024-01-10", 2500000, "Gestión", depto_id, "admin"),
            ("Ana Pérez", "ana.perez@ecotech.cl", "Calle Norte 45", "922222222", "2024-03-15", 1400000, "Instalación", depto_id, "empleado"),
            ("Luis Soto", "luis.soto@ecotech.cl", "Calle Sur 88", "933333333", "2024-05-20", 1350000, "Mantención", depto_id, "empleado"),
        ]
        emp_ids = []
        for emp in empleados:
            cursor.execute(
                f"""INSERT INTO empleado
                    (nombre, correo, direccion, telefono, fecha_contrato, salario, competencia, departamento_id, rol)
                    VALUES ({p}, {p}, {p}, {p}, {p}, {p}, {p}, {p}, {p})""",
                emp,
            )
            emp_ids.append(cursor.lastrowid)

        # 3. Usuarios con hash seguro PBKDF2-SHA256
        usuarios = [
            ("admin", Usuario.generar_hash_password("Admin123!"), "admin", emp_ids[0], 1),
            ("anaperez", Usuario.generar_hash_password("Clave123!"), "empleado", emp_ids[1], 1),
            ("luissoto", Usuario.generar_hash_password("Clave123!"), "empleado", emp_ids[2], 1),
        ]
        for usr in usuarios:
            cursor.execute(
                f"""INSERT INTO usuario (username, password_hash, rol, empleado_id, activo)
                    VALUES ({p}, {p}, {p}, {p}, {p})""",
                usr,
            )

        # 4. Proyecto inicial activo y asignaciones
        cursor.execute(
            f"""INSERT INTO proyecto (nombre, descripcion, fecha_inicio, estado, ubicacion, pais)
                VALUES ({p}, {p}, {p}, {p}, {p}, {p})""",
            ("Planta Solar Norte", "Instalación de paneles fotovoltaicos", "2025-01-15", "activo", "Antofagasta", "Chile"),
        )
        proy_id = cursor.lastrowid

        for emp_id in (emp_ids[1], emp_ids[2]):
            cursor.execute(
                f"INSERT INTO empleado_proyecto (empleado_id, proyecto_id) VALUES ({p}, {p})",
                (emp_id, proy_id),
            )

        conexion.commit()
    except Exception:
        if conexion:
            conexion.rollback()
        print("Error al cargar datos de prueba iniciales.")
    finally:
        if cursor:
            cursor.close()
        if conexion:
            conexion.close()


if __name__ == "__main__":
    if crear_tablas():
        cargar_datos_prueba()
        print("Base de datos y datos de prueba preparados correctamente.")