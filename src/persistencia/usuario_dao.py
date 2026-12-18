# src/persistencia/usuario_dao.py
from dominio.usuario import Usuario
from persistencia.conexion import abrir_conexion, obtener_placeholder


class UsuarioDAO:
    def crear(self, usuario: Usuario) -> int:
        conexion = None
        cursor = None
        p = obtener_placeholder()
        try:
            conexion = abrir_conexion()
            cursor = conexion.cursor()
            cursor.execute(
                f"""INSERT INTO usuario (username, password_hash, rol, empleado_id, activo)
                    VALUES ({p}, {p}, {p}, {p}, {p})""",
                (usuario.username, usuario.password_hash, usuario.rol, usuario.empleado_id, 1 if usuario.activo else 0),
            )
            conexion.commit()
            usuario.id = cursor.lastrowid
            return usuario.id
        except Exception:
            if conexion:
                conexion.rollback()
            raise RuntimeError("No se pudo crear el usuario (verifique que el nombre de usuario no exista).")
        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()

    def obtener_por_username(self, username: str) -> Usuario | None:
        conexion = None
        cursor = None
        p = obtener_placeholder()
        try:
            conexion = abrir_conexion()
            cursor = conexion.cursor()
            cursor.execute(
                f"""SELECT id, username, password_hash, rol, empleado_id, activo
                    FROM usuario WHERE username = {p}""",
                (username.strip().lower(),),
            )
            f = cursor.fetchone()
            if not f:
                return None
            return Usuario(
                id=f[0],
                username=f[1],
                password_hash=f[2],
                rol=f[3],
                empleado_id=f[4],
                activo=bool(f[5]),
            )
        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()