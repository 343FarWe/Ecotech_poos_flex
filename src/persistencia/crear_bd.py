# src/persistencia/crear_bd.py
import os
import re
import sys
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parent.parent
if str(SRC_DIR) not in sys.path:
    sys.path.append(str(SRC_DIR))

from persistencia.conexion import abrir_conexion, obtener_motor


def asegurar_base_mysql() -> None:
    """Crea la base de datos en MySQL/MariaDB si todavía no existe."""
    if obtener_motor() != "mysql":
        return
    import pymysql

    nombre_bd = os.getenv("DB_NAME", "ecotech").strip()
    if not re.fullmatch(r"[A-Za-z0-9_]+", nombre_bd):
        raise ValueError("DB_NAME solo puede contener letras, números y guion bajo.")

    con = pymysql.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", ""),
        charset="utf8mb4",
    )
    try:
        with con.cursor() as cur:
            cur.execute(
                f"CREATE DATABASE IF NOT EXISTS `{nombre_bd}` "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
        con.commit()
    finally:
        con.close()


def obtener_sentencias_sql(motor: str) -> list[str]:
    if motor == "sqlite":
        return [
            "PRAGMA foreign_keys = ON;",
            """
            CREATE TABLE IF NOT EXISTS departamento (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT NOT NULL UNIQUE,
                codigo TEXT NOT NULL UNIQUE,
                gerente_id INTEGER,
                FOREIGN KEY (gerente_id) REFERENCES empleado(id) ON DELETE SET NULL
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
                salario REAL NOT NULL DEFAULT 0 CHECK (salario >= 0),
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
                activo INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1)),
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
            codigo VARCHAR(20) NOT NULL UNIQUE,
            gerente_id INT NULL
        ) ENGINE=InnoDB;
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
            departamento_id INT NULL,
            rol VARCHAR(20) NOT NULL DEFAULT 'empleado',
            CHECK (salario >= 0),
            CHECK (rol IN ('admin', 'empleado')),
            FOREIGN KEY (departamento_id) REFERENCES departamento(id) ON DELETE SET NULL
        ) ENGINE=InnoDB;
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
        ) ENGINE=InnoDB;
        """,
        """
        CREATE TABLE IF NOT EXISTS empleado_proyecto (
            empleado_id INT NOT NULL,
            proyecto_id INT NOT NULL,
            PRIMARY KEY (empleado_id, proyecto_id),
            FOREIGN KEY (empleado_id) REFERENCES empleado(id) ON DELETE CASCADE,
            FOREIGN KEY (proyecto_id) REFERENCES proyecto(id) ON DELETE CASCADE
        ) ENGINE=InnoDB;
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
        ) ENGINE=InnoDB;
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
            CHECK (activo IN (0, 1)),
            FOREIGN KEY (empleado_id) REFERENCES empleado(id) ON DELETE SET NULL
        ) ENGINE=InnoDB;
        """,
    ]


def _asegurar_columna_gerente_id(cursor, motor: str) -> None:
    """Agrega gerente_id (y su FK en MySQL) si se abre una base creada con una versión previa."""
    if motor == "sqlite":
        cursor.execute("PRAGMA table_info(departamento);")
        columnas = {fila["name"] for fila in cursor.fetchall()}
        if "gerente_id" not in columnas:
            cursor.execute(
                "ALTER TABLE departamento ADD COLUMN gerente_id INTEGER "
                "REFERENCES empleado(id) ON DELETE SET NULL;"
            )
        return

    # MySQL / MariaDB
    cursor.execute(
        """
        SELECT COUNT(*) AS total
        FROM information_schema.COLUMNS
        WHERE TABLE_SCHEMA = DATABASE()
          AND TABLE_NAME = 'departamento'
          AND COLUMN_NAME = 'gerente_id'
        """
    )
    if cursor.fetchone()["total"] == 0:
        cursor.execute("ALTER TABLE departamento ADD COLUMN gerente_id INT NULL;")

    cursor.execute(
        """
        SELECT COUNT(*) AS total
        FROM information_schema.TABLE_CONSTRAINTS
        WHERE CONSTRAINT_SCHEMA = DATABASE()
          AND TABLE_NAME = 'departamento'
          AND CONSTRAINT_NAME = 'fk_departamento_gerente'
        """
    )
    if cursor.fetchone()["total"] == 0:
        cursor.execute(
            """
            ALTER TABLE departamento
            ADD CONSTRAINT fk_departamento_gerente
            FOREIGN KEY (gerente_id) REFERENCES empleado(id) ON DELETE SET NULL
            """
        )


def crear_tablas() -> bool:
    conexion = None
    cursor = None
    try:
        motor = obtener_motor()
        if motor == "mysql":
            asegurar_base_mysql()

        conexion = abrir_conexion()
        cursor = conexion.cursor()
        for sql in obtener_sentencias_sql(motor):
            cursor.execute(sql)
        _asegurar_columna_gerente_id(cursor, motor)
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


if __name__ == "__main__":
    if crear_tablas():
        print("Esquema de base de datos preparado correctamente.")