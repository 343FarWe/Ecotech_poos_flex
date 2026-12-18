# src/persistencia/departamento_dao.py
from dominio.departamento import Departamento
from persistencia.conexion import abrir_conexion, obtener_placeholder


class DepartamentoDAO:
    def crear(self, departamento: Departamento) -> int:
        conexion = None
        cursor = None
        p = obtener_placeholder()
        try:
            conexion = abrir_conexion()
            cursor = conexion.cursor()
            cursor.execute(
                f"INSERT INTO departamento (nombre, codigo) VALUES ({p}, {p})",
                (departamento.nombre, departamento.codigo),
            )
            conexion.commit()
            departamento.id = cursor.lastrowid
            return departamento.id
        except Exception as exc:
            if conexion:
                conexion.rollback()
            raise RuntimeError(
                "No se pudo guardar el departamento (verifique que nombre/código no estén duplicados)."
            ) from exc
        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()

    def listar_todos(self) -> list[Departamento]:
        conexion = None
        cursor = None
        try:
            conexion = abrir_conexion()
            cursor = conexion.cursor()
            cursor.execute("SELECT id, nombre, codigo FROM departamento ORDER BY id")
            filas = cursor.fetchall()
            return [
                Departamento(nombre=f["nombre"], codigo=f["codigo"], id=f["id"])
                for f in filas
            ]
        except Exception as exc:
            raise RuntimeError("Error al listar departamentos.") from exc
        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()

    def obtener_por_id(self, departamento_id: int) -> Departamento | None:
        conexion = None
        cursor = None
        p = obtener_placeholder()
        try:
            conexion = abrir_conexion()
            cursor = conexion.cursor()
            cursor.execute(
                f"SELECT id, nombre, codigo FROM departamento WHERE id = {p}",
                (departamento_id,),
            )
            f = cursor.fetchone()
            if not f:
                return None
            return Departamento(nombre=f["nombre"], codigo=f["codigo"], id=f["id"])
        except Exception as exc:
            raise RuntimeError("Error al buscar departamento.") from exc
        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()

    def actualizar(self, departamento: Departamento) -> bool:
        conexion = None
        cursor = None
        p = obtener_placeholder()
        try:
            conexion = abrir_conexion()
            cursor = conexion.cursor()
            cursor.execute(
                f"UPDATE departamento SET nombre = {p}, codigo = {p} WHERE id = {p}",
                (departamento.nombre, departamento.codigo, departamento.id),
            )
            conexion.commit()
            return cursor.rowcount > 0
        except Exception as exc:
            if conexion:
                conexion.rollback()
            raise RuntimeError(
                "No se pudo actualizar el departamento (verifique que nombre/código no estén duplicados)."
            ) from exc
        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()

    def eliminar(self, departamento_id: int) -> bool:
        conexion = None
        cursor = None
        p = obtener_placeholder()
        try:
            conexion = abrir_conexion()
            cursor = conexion.cursor()
            cursor.execute(f"DELETE FROM departamento WHERE id = {p}", (departamento_id,))
            conexion.commit()
            return cursor.rowcount > 0
        except Exception as exc:
            if conexion:
                conexion.rollback()
            raise RuntimeError(
                "No se pudo eliminar el departamento (puede tener empleados asociados)."
            ) from exc
        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()