# src/persistencia/proyecto_dao.py
from datetime import date
from dominio.proyecto import Proyecto
from persistencia.conexion import abrir_conexion, obtener_placeholder


def _a_date(valor):
    if isinstance(valor, date):
        return valor
    if isinstance(valor, str) and valor:
        return date.fromisoformat(valor)
    return None


class ProyectoDAO:
    def crear(self, proyecto: Proyecto) -> int:
        conexion = None
        cursor = None
        p = obtener_placeholder()
        fecha_inicio = (
            proyecto.fecha_inicio.isoformat()
            if isinstance(proyecto.fecha_inicio, date)
            else proyecto.fecha_inicio
        )
        try:
            conexion = abrir_conexion()
            cursor = conexion.cursor()
            cursor.execute(
                f"""INSERT INTO proyecto (nombre, descripcion, fecha_inicio, estado, ubicacion, pais)
                    VALUES ({p}, {p}, {p}, {p}, {p}, {p})""",
                (
                    proyecto.nombre,
                    proyecto.descripcion,
                    fecha_inicio,
                    proyecto.estado,
                    proyecto.ubicacion,
                    proyecto.pais,
                ),
            )
            conexion.commit()
            proyecto.id = cursor.lastrowid
            return proyecto.id
        except Exception as exc:
            if conexion:
                conexion.rollback()
            raise RuntimeError("No se pudo crear el proyecto.") from exc
        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()

    def _mapear_fila(self, f) -> Proyecto:
        return Proyecto(
            id=f["id"],
            nombre=f["nombre"],
            descripcion=f["descripcion"] or "",
            fecha_inicio=_a_date(f["fecha_inicio"]),
            estado=f["estado"],
            ubicacion=f["ubicacion"],
            pais=f["pais"],
            fecha_cierre=_a_date(f["fecha_cierre"]),
        )

    def listar_todos(self) -> list[Proyecto]:
        conexion = None
        cursor = None
        try:
            conexion = abrir_conexion()
            cursor = conexion.cursor()
            cursor.execute("SELECT * FROM proyecto ORDER BY id")
            return [self._mapear_fila(f) for f in cursor.fetchall()]
        except Exception as exc:
            raise RuntimeError("Error al listar proyectos.") from exc
        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()

    def listar_por_empleado(self, empleado_id: int) -> list[Proyecto]:
        conexion = None
        cursor = None
        p = obtener_placeholder()
        try:
            conexion = abrir_conexion()
            cursor = conexion.cursor()
            cursor.execute(
                f"""SELECT p.*
                    FROM proyecto p
                    INNER JOIN empleado_proyecto ep ON ep.proyecto_id = p.id
                    WHERE ep.empleado_id = {p}
                    ORDER BY p.id""",
                (empleado_id,),
            )
            return [self._mapear_fila(f) for f in cursor.fetchall()]
        except Exception as exc:
            raise RuntimeError("Error al listar proyectos del empleado.") from exc
        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()

    def obtener_por_id(self, proyecto_id: int) -> Proyecto | None:
        conexion = None
        cursor = None
        p = obtener_placeholder()
        try:
            conexion = abrir_conexion()
            cursor = conexion.cursor()
            cursor.execute(f"SELECT * FROM proyecto WHERE id = {p}", (proyecto_id,))
            f = cursor.fetchone()
            return self._mapear_fila(f) if f else None
        except Exception as exc:
            raise RuntimeError("Error al buscar proyecto.") from exc
        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()

    def actualizar(self, proyecto: Proyecto) -> bool:
        conexion = None
        cursor = None
        p = obtener_placeholder()
        fecha_inicio = (
            proyecto.fecha_inicio.isoformat()
            if isinstance(proyecto.fecha_inicio, date)
            else proyecto.fecha_inicio
        )
        fecha_cierre = (
            proyecto.fecha_cierre.isoformat()
            if isinstance(proyecto.fecha_cierre, date)
            else proyecto.fecha_cierre
        )
        try:
            conexion = abrir_conexion()
            cursor = conexion.cursor()
            cursor.execute(
                f"""UPDATE proyecto
                    SET nombre = {p}, descripcion = {p}, fecha_inicio = {p},
                        estado = {p}, ubicacion = {p}, pais = {p}, fecha_cierre = {p}
                    WHERE id = {p}""",
                (
                    proyecto.nombre,
                    proyecto.descripcion,
                    fecha_inicio,
                    proyecto.estado,
                    proyecto.ubicacion,
                    proyecto.pais,
                    fecha_cierre,
                    proyecto.id,
                ),
            )
            conexion.commit()
            return cursor.rowcount > 0
        except Exception as exc:
            if conexion:
                conexion.rollback()
            raise RuntimeError("No se pudo actualizar el proyecto.") from exc
        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()

    def actualizar_estado(self, proyecto: Proyecto) -> None:
        conexion = None
        cursor = None
        p = obtener_placeholder()
        fecha_cierre = (
            proyecto.fecha_cierre.isoformat()
            if isinstance(proyecto.fecha_cierre, date)
            else proyecto.fecha_cierre
        )
        try:
            conexion = abrir_conexion()
            cursor = conexion.cursor()
            cursor.execute(
                f"UPDATE proyecto SET estado = {p}, fecha_cierre = {p} WHERE id = {p}",
                (proyecto.estado, fecha_cierre, proyecto.id),
            )
            conexion.commit()
        except Exception as exc:
            if conexion:
                conexion.rollback()
            raise RuntimeError("No se pudo actualizar el estado del proyecto.") from exc
        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()

    def eliminar(self, proyecto_id: int) -> bool:
        conexion = None
        cursor = None
        p = obtener_placeholder()
        try:
            conexion = abrir_conexion()
            cursor = conexion.cursor()
            cursor.execute(f"DELETE FROM proyecto WHERE id = {p}", (proyecto_id,))
            conexion.commit()
            return cursor.rowcount > 0
        except Exception as exc:
            if conexion:
                conexion.rollback()
            raise RuntimeError(
                "No se pudo eliminar el proyecto (puede tener registros de horas asociados)."
            ) from exc
        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()