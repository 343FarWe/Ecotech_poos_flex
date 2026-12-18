# src/persistencia/registro_tiempo_dao.py
from datetime import date
from dominio.proyecto import Proyecto
from dominio.registro_tiempo import RegistroTiempo
from persistencia.conexion import abrir_conexion, obtener_placeholder


def _a_date(valor):
    if isinstance(valor, date):
        return valor
    if isinstance(valor, str) and valor:
        return date.fromisoformat(valor)
    return None


class RegistroTiempoDAO:
    def crear(self, registro: RegistroTiempo) -> int:
        conexion = None
        cursor = None
        p = obtener_placeholder()
        fecha_str = (
            registro.fecha.isoformat()
            if isinstance(registro.fecha, date)
            else registro.fecha
        )
        fecha_rev = (
            registro.fecha_revision.isoformat()
            if isinstance(registro.fecha_revision, date)
            else registro.fecha_revision
        )
        try:
            conexion = abrir_conexion()
            cursor = conexion.cursor()
            cursor.execute(
                f"""INSERT INTO registro_tiempo
                    (empleado_id, proyecto_id, fecha, horas, descripcion, estado, motivo_rechazo, revisado_por, fecha_revision)
                    VALUES ({p}, {p}, {p}, {p}, {p}, {p}, {p}, {p}, {p})""",
                (
                    registro.empleado_id,
                    registro.proyecto.id,
                    fecha_str,
                    registro.horas,
                    registro.descripcion,
                    registro.estado,
                    registro.motivo_rechazo,
                    registro.revisado_por,
                    fecha_rev,
                ),
            )
            conexion.commit()
            registro.id_registro = cursor.lastrowid
            return registro.id_registro
        except Exception as exc:
            if conexion:
                conexion.rollback()
            raise RuntimeError("No se pudo guardar el registro de horas.") from exc
        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()

    def _mapear_fila(self, f) -> RegistroTiempo:
        proyecto = Proyecto(
            id=f["proyecto_id"],
            nombre=f["proyecto_nombre"],
            descripcion=f["proyecto_descripcion"] or "",
            fecha_inicio=_a_date(f["proyecto_fecha_inicio"]),
            estado=f["proyecto_estado"],
            ubicacion=f["proyecto_ubicacion"],
            pais=f["proyecto_pais"],
            fecha_cierre=_a_date(f["proyecto_fecha_cierre"]),
        )
        return RegistroTiempo(
            id_registro=f["id"],
            proyecto=proyecto,
            empleado_id=f["empleado_id"],
            empleado_nombre=f["empleado_nombre"],
            fecha=_a_date(f["fecha"]),
            horas=float(f["horas"]),
            descripcion=f["descripcion"] or "",
            estado=f["estado"],
            motivo_rechazo=f["motivo_rechazo"],
            revisado_por=f["revisado_por"],
            fecha_revision=_a_date(f["fecha_revision"]),
        )

    def _sql_base(self) -> str:
        return """
            SELECT r.*,
                   e.nombre AS empleado_nombre,
                   p.nombre AS proyecto_nombre,
                   p.descripcion AS proyecto_descripcion,
                   p.fecha_inicio AS proyecto_fecha_inicio,
                   p.estado AS proyecto_estado,
                   p.ubicacion AS proyecto_ubicacion,
                   p.pais AS proyecto_pais,
                   p.fecha_cierre AS proyecto_fecha_cierre
            FROM registro_tiempo r
            INNER JOIN empleado e ON e.id = r.empleado_id
            INNER JOIN proyecto p ON p.id = r.proyecto_id
        """

    def obtener_por_id(self, registro_id: int) -> RegistroTiempo | None:
        conexion = None
        cursor = None
        p = obtener_placeholder()
        try:
            conexion = abrir_conexion()
            cursor = conexion.cursor()
            cursor.execute(f"{self._sql_base()} WHERE r.id = {p}", (registro_id,))
            f = cursor.fetchone()
            return self._mapear_fila(f) if f else None
        except Exception as exc:
            raise RuntimeError("Error al buscar registro de tiempo.") from exc
        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()

    def listar_todos(self) -> list[RegistroTiempo]:
        conexion = None
        cursor = None
        try:
            conexion = abrir_conexion()
            cursor = conexion.cursor()
            cursor.execute(f"{self._sql_base()} ORDER BY r.fecha DESC, r.id DESC")
            return [self._mapear_fila(f) for f in cursor.fetchall()]
        except Exception as exc:
            raise RuntimeError("Error al listar registros de tiempo.") from exc
        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()

    def listar_por_empleado(self, empleado_id: int) -> list[RegistroTiempo]:
        conexion = None
        cursor = None
        p = obtener_placeholder()
        try:
            conexion = abrir_conexion()
            cursor = conexion.cursor()
            cursor.execute(
                f"{self._sql_base()} WHERE r.empleado_id = {p} ORDER BY r.fecha DESC, r.id DESC",
                (empleado_id,),
            )
            return [self._mapear_fila(f) for f in cursor.fetchall()]
        except Exception as exc:
            raise RuntimeError("Error al listar registros del empleado.") from exc
        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()

    def listar_por_proyecto(self, proyecto_id: int) -> list[RegistroTiempo]:
        conexion = None
        cursor = None
        p = obtener_placeholder()
        try:
            conexion = abrir_conexion()
            cursor = conexion.cursor()
            cursor.execute(
                f"{self._sql_base()} WHERE r.proyecto_id = {p} ORDER BY r.fecha DESC, r.id DESC",
                (proyecto_id,),
            )
            return [self._mapear_fila(f) for f in cursor.fetchall()]
        except Exception as exc:
            raise RuntimeError("Error al listar registros del proyecto.") from exc
        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()

    def listar_pendientes(self) -> list[RegistroTiempo]:
        conexion = None
        cursor = None
        try:
            conexion = abrir_conexion()
            cursor = conexion.cursor()
            cursor.execute(
                f"{self._sql_base()} WHERE r.estado = 'pendiente' ORDER BY r.fecha ASC, r.id ASC"
            )
            return [self._mapear_fila(f) for f in cursor.fetchall()]
        except Exception as exc:
            raise RuntimeError("Error al listar registros pendientes.") from exc
        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()

    def actualizar(self, registro: RegistroTiempo) -> bool:
        conexion = None
        cursor = None
        p = obtener_placeholder()
        fecha_str = (
            registro.fecha.isoformat()
            if isinstance(registro.fecha, date)
            else registro.fecha
        )
        fecha_rev = (
            registro.fecha_revision.isoformat()
            if isinstance(registro.fecha_revision, date)
            else registro.fecha_revision
        )
        try:
            conexion = abrir_conexion()
            cursor = conexion.cursor()
            cursor.execute(
                f"""UPDATE registro_tiempo
                    SET fecha = {p}, horas = {p}, descripcion = {p}, estado = {p},
                        motivo_rechazo = {p}, revisado_por = {p}, fecha_revision = {p}
                    WHERE id = {p}""",
                (
                    fecha_str,
                    registro.horas,
                    registro.descripcion,
                    registro.estado,
                    registro.motivo_rechazo,
                    registro.revisado_por,
                    fecha_rev,
                    registro.id_registro,
                ),
            )
            conexion.commit()
            return cursor.rowcount > 0
        except Exception as exc:
            if conexion:
                conexion.rollback()
            raise RuntimeError("No se pudo actualizar el registro de tiempo.") from exc
        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()

    def eliminar(self, registro_id: int) -> bool:
        conexion = None
        cursor = None
        p = obtener_placeholder()
        try:
            conexion = abrir_conexion()
            cursor = conexion.cursor()
            cursor.execute(f"DELETE FROM registro_tiempo WHERE id = {p}", (registro_id,))
            conexion.commit()
            return cursor.rowcount > 0
        except Exception as exc:
            if conexion:
                conexion.rollback()
            raise RuntimeError("No se pudo eliminar el registro de tiempo.") from exc
        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()