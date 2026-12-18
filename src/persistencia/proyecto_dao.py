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
        fecha_inicio = proyecto.fecha_inicio.isoformat() if isinstance(proyecto.fecha_inicio, date) else proyecto.fecha_inicio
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
        except Exception:
            if conexion:
                conexion.rollback()
            raise RuntimeError("No se pudo crear el proyecto (verifique que el nombre no esté duplicado).")
        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()

    def _mapear_fila(self, f) -> Proyecto:
        return Proyecto(
            id=f[0],
            nombre=f[1],
            descripcion=f[2] or "",
            fecha_inicio=_a_date(f[3]),
            estado=f[4],
            ubicacion=f[5],
            pais=f[6],
            fecha_cierre=_a_date(f[7]),
        )

    def listar_todos(self) -> list[Proyecto]:
        conexion = None
        cursor = None
        try:
            conexion = abrir_conexion()
            cursor = conexion.cursor()
            cursor.execute(
                """SELECT id, nombre, descripcion, fecha_inicio, estado, ubicacion, pais, fecha_cierre
                   FROM proyecto ORDER BY nombre"""
            )
            return [self._mapear_fila(f) for f in cursor.fetchall()]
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
                f"""SELECT pr.id, pr.nombre, pr.descripcion, pr.fecha_inicio, pr.estado,
                           pr.ubicacion, pr.pais, pr.fecha_cierre
                    FROM proyecto pr
                    INNER JOIN empleado_proyecto ep ON pr.id = ep.proyecto_id
                    WHERE ep.empleado_id = {p}
                    ORDER BY pr.nombre""",
                (empleado_id,),
            )
            return [self._mapear_fila(f) for f in cursor.fetchall()]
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
            cursor.execute(
                f"""SELECT id, nombre, descripcion, fecha_inicio, estado, ubicacion, pais, fecha_cierre
                    FROM proyecto WHERE id = {p}""",
                (proyecto_id,),
            )
            f = cursor.fetchone()
            return self._mapear_fila(f) if f else None
        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()

    def actualizar_estado(self, proyecto: Proyecto) -> bool:
        """Persiste el cierre de un proyecto (estado y fecha_cierre)."""
        conexion = None
        cursor = None
        p = obtener_placeholder()
        fecha_cierre = proyecto.fecha_cierre.isoformat() if isinstance(proyecto.fecha_cierre, date) else proyecto.fecha_cierre
        try:
            conexion = abrir_conexion()
            cursor = conexion.cursor()
            cursor.execute(
                f"UPDATE proyecto SET estado = {p}, fecha_cierre = {p} WHERE id = {p}",
                (proyecto.estado, fecha_cierre, proyecto.id),
            )
            conexion.commit()
            return cursor.rowcount > 0
        except Exception:
            if conexion:
                conexion.rollback()
            raise RuntimeError("No se pudo actualizar el estado del proyecto.")
        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()