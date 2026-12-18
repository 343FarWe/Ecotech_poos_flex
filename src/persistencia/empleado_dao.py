# src/persistencia/empleado_dao.py
from datetime import date
from dominio.empleado import Empleado
from dominio.departamento import Departamento
from persistencia.conexion import abrir_conexion, obtener_placeholder


def _a_date(valor):
    if isinstance(valor, date):
        return valor
    if isinstance(valor, str) and valor:
        return date.fromisoformat(valor)
    return None


class EmpleadoDAO:
    def crear(self, empleado: Empleado) -> int:
        conexion = None
        cursor = None
        p = obtener_placeholder()
        depto_id = empleado.departamento.id if empleado.departamento else None
        fecha_str = empleado.fecha_contrato.isoformat() if isinstance(empleado.fecha_contrato, date) else empleado.fecha_contrato
        try:
            conexion = abrir_conexion()
            cursor = conexion.cursor()
            cursor.execute(
                f"""INSERT INTO empleado
                    (nombre, correo, direccion, telefono, fecha_contrato, salario, competencia, departamento_id, rol)
                    VALUES ({p}, {p}, {p}, {p}, {p}, {p}, {p}, {p}, {p})""",
                (
                    empleado.nombre,
                    empleado.correo,
                    empleado.direccion,
                    empleado.telefono,
                    fecha_str,
                    empleado.salario,
                    empleado.competencia,
                    depto_id,
                    empleado.rol,
                ),
            )
            conexion.commit()
            empleado.id = cursor.lastrowid
            return empleado.id
        except Exception:
            if conexion:
                conexion.rollback()
            raise RuntimeError("No se pudo registrar el empleado (verifique que el correo no esté duplicado).")
        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()

    def _mapear_fila(self, f) -> Empleado:
        depto = Departamento(id=f[8], nombre=f[10], codigo=f[11]) if f[8] is not None else None
        return Empleado(
            id=f[0],
            nombre=f[1],
            correo=f[2],
            direccion=f[3],
            telefono=f[4],
            fecha_contrato=_a_date(f[5]),
            salario=float(f[6]) if f[6] is not None else 0.0,
            competencia=f[7],
            departamento=depto,
            rol=f[9],
        )

    def listar_todos(self) -> list[Empleado]:
        conexion = None
        cursor = None
        try:
            conexion = abrir_conexion()
            cursor = conexion.cursor()
            cursor.execute(
                """SELECT e.id, e.nombre, e.correo, e.direccion, e.telefono, e.fecha_contrato,
                          e.salario, e.competencia, e.departamento_id, e.rol,
                          d.nombre, d.codigo
                   FROM empleado e
                   LEFT JOIN departamento d ON e.departamento_id = d.id
                   ORDER BY e.nombre"""
            )
            return [self._mapear_fila(f) for f in cursor.fetchall()]
        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()

    def obtener_por_id(self, empleado_id: int) -> Empleado | None:
        conexion = None
        cursor = None
        p = obtener_placeholder()
        try:
            conexion = abrir_conexion()
            cursor = conexion.cursor()
            cursor.execute(
                f"""SELECT e.id, e.nombre, e.correo, e.direccion, e.telefono, e.fecha_contrato,
                           e.salario, e.competencia, e.departamento_id, e.rol,
                           d.nombre, d.codigo
                    FROM empleado e
                    LEFT JOIN departamento d ON e.departamento_id = d.id
                    WHERE e.id = {p}""",
                (empleado_id,),
            )
            f = cursor.fetchone()
            return self._mapear_fila(f) if f else None
        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()

    def asignar_a_proyecto(self, empleado_id: int, proyecto_id: int) -> None:
        conexion = None
        cursor = None
        p = obtener_placeholder()
        try:
            conexion = abrir_conexion()
            cursor = conexion.cursor()
            cursor.execute(
                f"INSERT INTO empleado_proyecto (empleado_id, proyecto_id) VALUES ({p}, {p})",
                (empleado_id, proyecto_id),
            )
            conexion.commit()
        except Exception:
            if conexion:
                conexion.rollback()
            raise RuntimeError("No se pudo asignar el empleado al proyecto (puede que ya esté asignado).")
        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()

    def esta_asignado_a_proyecto(self, empleado_id: int, proyecto_id: int) -> bool:
        conexion = None
        cursor = None
        p = obtener_placeholder()
        try:
            conexion = abrir_conexion()
            cursor = conexion.cursor()
            cursor.execute(
                f"SELECT 1 FROM empleado_proyecto WHERE empleado_id = {p} AND proyecto_id = {p}",
                (empleado_id, proyecto_id),
            )
            return cursor.fetchone() is not None
        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()