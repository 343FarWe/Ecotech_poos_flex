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
                (
                    usuario.username,
                    usuario.password_hash,
                    usuario.rol,
                    usuario.empleado_id,
                    1 if usuario.activo else 0,
                ),
            )
            conexion.commit()
            usuario.id = cursor.lastrowid
            return usuario.id
        except Exception as exc:
            if conexion:
                conexion.rollback()
            raise RuntimeError(
                "No se pudo crear el usuario (verifique que el nombre de usuario no exista)."
            ) from exc
        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()

    def obtener_por_username(self, username: str) -> Usuario | None:
        if not isinstance(username, str):
            return None
        conexion = None
        cursor = None
        p = obtener_placeholder()
        try:
            conexion = abrir_conexion()
            cursor = conexion.cursor()
            cursor.execute(
                f"SELECT * FROM usuario WHERE username = {p}",
                (username.strip().lower(),),
            )
            f = cursor.fetchone()
            if not f:
                return None
            return Usuario(
                id=f["id"],
                username=f["username"],
                password_hash=f["password_hash"],
                rol=f["rol"],
                empleado_id=f["empleado_id"],
                activo=bool(f["activo"]),
            )
        except Exception as exc:
            raise RuntimeError("Error al consultar usuario.") from exc
        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()

    def listar_todos(self) -> list[Usuario]:
        conexion = None
        cursor = None
        try:
            conexion = abrir_conexion()
            cursor = conexion.cursor()
            cursor.execute("SELECT * FROM usuario ORDER BY id")
            return [
                Usuario(
                    id=f["id"],
                    username=f["username"],
                    password_hash=f["password_hash"],
                    rol=f["rol"],
                    empleado_id=f["empleado_id"],
                    activo=bool(f["activo"]),
                )
                for f in cursor.fetchall()
            ]
        except Exception as exc:
            raise RuntimeError("Error al listar usuarios.") from exc
        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()

    def actualizar_rol(self, usuario_id: int, nuevo_rol: str) -> bool:
        conexion = None
        cursor = None
        p = obtener_placeholder()
        try:
            conexion = abrir_conexion()
            cursor = conexion.cursor()
            cursor.execute(
                f"UPDATE usuario SET rol = {p} WHERE id = {p}",
                (nuevo_rol.strip().lower(), usuario_id),
            )
            conexion.commit()
            return cursor.rowcount > 0
        except Exception as exc:
            if conexion:
                conexion.rollback()
            raise RuntimeError("No se pudo actualizar el rol del usuario.") from exc
        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()

    def desactivar(self, usuario_id: int) -> bool:
        conexion = None
        cursor = None
        p = obtener_placeholder()
        try:
            conexion = abrir_conexion()
            cursor = conexion.cursor()
            cursor.execute(
                f"UPDATE usuario SET activo = 0 WHERE id = {p}",
                (usuario_id,),
            )
            conexion.commit()
            return cursor.rowcount > 0
        except Exception as exc:
            if conexion:
                conexion.rollback()
            raise RuntimeError("No se pudo desactivar el usuario.") from exc
        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()

    def eliminar(self, usuario_id: int) -> bool:
        conexion = None
        cursor = None
        p = obtener_placeholder()
        try:
            conexion = abrir_conexion()
            cursor = conexion.cursor()
            cursor.execute(f"DELETE FROM usuario WHERE id = {p}", (usuario_id,))
            conexion.commit()
            return cursor.rowcount > 0
        except Exception as exc:
            if conexion:
                conexion.rollback()
            raise RuntimeError("No se pudo eliminar el usuario.") from exc
        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()