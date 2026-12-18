# src/persistencia/conexion.py
import os
import sqlite3
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent.parent

try:
    from dotenv import load_dotenv
    load_dotenv(RAIZ / ".env")
except ImportError:
    pass


def obtener_motor() -> str:
    """Retorna 'sqlite' o 'mysql' según la variable de entorno DB_ENGINE."""
    return os.getenv("DB_ENGINE", "sqlite").strip().lower()


def obtener_placeholder() -> str:
    """Retorna '?' para SQLite o '%s' para MySQL (consultas parametrizadas)."""
    return "?" if obtener_motor() == "sqlite" else "%s"


def abrir_conexion():
    """Abre y retorna una conexión activa según el motor configurado en .env."""
    motor = obtener_motor()

    if motor == "sqlite":
        ruta_bd = os.getenv("SQLITE_PATH") or os.getenv("DB_NAME", "ecotech.db")
        ruta = Path(ruta_bd)
        if not ruta.is_absolute():
            ruta = RAIZ / ruta
        conexion = sqlite3.connect(str(ruta))
        conexion.row_factory = sqlite3.Row
        conexion.execute("PRAGMA foreign_keys = ON;")
        return conexion

    if motor == "mysql":
        try:
            import pymysql
        except ImportError as exc:
            raise ImportError(
                "Falta la librería 'PyMySQL'. Instálala con: pip install PyMySQL"
            ) from exc

        return pymysql.connect(
            host=os.getenv("DB_HOST", "localhost"),
            port=int(os.getenv("DB_PORT", "3306")),
            user=os.getenv("DB_USER", "root"),
            password=os.getenv("DB_PASSWORD", ""),
            database=os.getenv("DB_NAME", "ecotech"),
            charset="utf8mb4",
            cursorclass=pymysql.cursors.DictCursor,
        )

    raise ValueError(f"Motor de base de datos no soportado: {motor}")