# src/main.py
import sys
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parent
if str(SRC_DIR) not in sys.path:
    sys.path.append(str(SRC_DIR))

from persistencia.crear_bd import crear_tablas
from servicios.auth_service import AuthService
from servicios.ecotech_service import EcoTechService
from presentacion.menus import menu_acceso, menu_admin, menu_empleado


def main():
    # Prepara el esquema (sin precargar semillas ni contraseñas automáticamente)
    if not crear_tablas():
        print("No se pudo iniciar la aplicación por un error en la base de datos.")
        return

    auth_service = AuthService()
    ecotech_service = EcoTechService()

    try:
        while True:
            usuario = menu_acceso(auth_service, ecotech_service)
            if usuario is None:
                print("Saliendo del sistema EcoTech Solutions. ¡Hasta pronto!")
                break

            try:
                if usuario.es_admin():
                    menu_admin(usuario, ecotech_service)
                else:
                    menu_empleado(usuario, ecotech_service)
            except (KeyboardInterrupt, EOFError):
                raise
            except Exception:
                print("\nAviso: La sesión finalizó por un error inesperado y fue cerrada de forma segura.")
    except (KeyboardInterrupt, EOFError):
        print("\n\nEjecución finalizada por el usuario. ¡Hasta pronto!")


if __name__ == "__main__":
    main()