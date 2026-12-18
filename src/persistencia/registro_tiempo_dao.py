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
        fecha_str = registro.fecha.isoformat() if isinstance(registro.fecha, date) else registro.fecha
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
                    None,
                ),
            )
            conexion.commit()
            registro.id_registro = cursor.lastrowid
            return registro.id_registro
        except Exception:
            if conexion:
                conexion.rollback()
            raise RuntimeError("No se pudo guardar el registro de tiempo.")
        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()

    def _mapear_fila(self, f) -> RegistroTiempo:
        proyecto = Proyecto(
            id=f[2],
            nombre=f[10],
            estado=f[11],
        )
        return RegistroTiempo(
            id_registro=f[0],
            empleado_id=f[1],
            empleado_nombre=f[9],
            proyecto=proyecto,
            fecha=_a_date(f[3]),
            horas=float(f[4]),
            descripcion=f[5] or "",
            estado=f[6],
            motivo_rechazo=f[7],
            revisado_por=f[8],
            fecha_revision=_a_date(f[12]),
        )

    def _sql_base(self) -> str:
        return """
            SELECT r.id, r.empleado_id, r.proyecto_id, r.fecha, r.horas, r.descripcion,
                   r.estado, r.motivo_rechazo, r.revisado_por,
                   e.nombre AS empleado_nombre,
                   p.nombre AS proyecto_nombre,
                   p.estado AS proyecto_estado,
                   r.fecha_revision
            FROM registro_tiempo r
            INNER JOIN empleado e ON r.empleado_id = e.id
            INNER JOIN proyecto p ON r.proyecto_id = p.id
        """

    def obtener_por_id(self, id_registro: int) -> RegistroTiempo | None:
        conexion = None
        cursor = None
        p = obtener_placeholder()
        try:
            conexion = abrir_conexion()
            cursor = conexion.cursor()
            cursor.execute(f"{self._sql_base()} WHERE r.id = {p}", (id_registro,))
            f = cursor.fetchone()
            return self._mapear_fila(f) if f else None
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
        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()

    def listar_pendientes(self) -> list[RegistroTiempo]:
        conexion = None
        cursor = None
        p = obtener_placeholder()
        try:
            conexion = abrir_conexion()
            cursor = conexion.cursor()
            cursor.execute(
                f"{self._sql_base()} WHERE r.estado = {p} AND p.estado = {p} ORDER BY r.fecha ASC",
                ("pendiente", "activo"),
            )
            return [self._mapear_fila(f) for f in cursor.fetchall()]
        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()

    def actualizar(self, registro: RegistroTiempo) -> bool:
        """Actualiza horas, fecha, descripción, estado, motivo y decisión de revisión."""
        conexion = None
        cursor = None
        p = obtener_placeholder()
        fecha_str = registro.fecha.isoformat() if isinstance(registro.fecha, date) else registro.fecha
        fecha_rev = registro.fecha_revision.isoformat() if isinstance(registro.fecha_revision, date) else registro.fecha_revision
        try:
            conexion = abrir_conexion()
            cursor = conexion.cursor()
            cursor.execute(
                f"""UPDATE registro_tiempo
                    SET fecha = {p}, horas = {p}, descripcion = {p},
                        estado = {p}, motivo_rechazo = {p}, revisado_por = {p}, fecha_revision = {p}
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
        except Exception:
            if conexion:
                conexion.rollback()
            raise RuntimeError("No se pudo actualizar el registro de tiempo.")
        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()