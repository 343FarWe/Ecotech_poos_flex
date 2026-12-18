# src/main.py
import sys
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parent
if str(SRC_DIR) not in sys.path:
    sys.path.append(str(SRC_DIR))

from persistencia.crear_bd import crear_tablas, cargar_datos_prueba
from servicios.auth_service import AuthService
from servicios.ecotech_service import EcoTechService
from presentacion.menus import solicitar_login, menu_admin, menu_empleado


def main():
    if not crear_tablas():
        print("No se pudo iniciar la aplicación por un error en la base de datos.")
        return

    cargar_datos_prueba()

    auth_service = AuthService()
    ecotech_service = EcoTechService()

    try:
        while True:
            try:
                usuario = solicitar_login(auth_service)
                if usuario.es_admin():
                    menu_admin(usuario, ecotech_service)
                else:
                    menu_empleado(usuario, ecotech_service)
            except (ValueError, PermissionError, RuntimeError) as error:
                print(f"\nError de acceso: {error}")

            continuar = input("\n¿Desea iniciar sesión con otro usuario? (s/n): ").strip().lower()
            if continuar != "s":
                print("Saliendo del sistema EcoTech Solutions. ¡Hasta pronto!")
                break
    except (KeyboardInterrupt, EOFError):
        print("\n\nEjecución finalizada por el usuario. ¡Hasta pronto!")


if __name__ == "__main__":
    main()