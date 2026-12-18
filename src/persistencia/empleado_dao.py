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
        fecha_str = (
            empleado.fecha_contrato.isoformat()
            if isinstance(empleado.fecha_contrato, date)
            else empleado.fecha_contrato
        )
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
        except Exception as exc:
            if conexion:
                conexion.rollback()
            raise RuntimeError(
                "No se pudo crear el empleado (verifique que el correo no esté duplicado)."
            ) from exc
        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()

    def _mapear_fila(self, fila) -> Empleado:
        depto = None
        if fila["departamento_id"] is not None:
            depto = Departamento(
                nombre=fila["depto_nombre"],
                codigo=fila["depto_codigo"],
                gerente_id=fila["depto_gerente_id"],
                id=fila["departamento_id"],
            )
        return Empleado(
            id=fila["id"],
            nombre=fila["nombre"],
            correo=fila["correo"],
            direccion=fila["direccion"],
            telefono=fila["telefono"],
            fecha_contrato=_a_date(fila["fecha_contrato"]),
            salario=float(fila["salario"]),
            competencia=fila["competencia"],
            departamento=depto,
            rol=fila["rol"],
        )

    def listar_todos(self) -> list[Empleado]:
        conexion = None
        cursor = None
        try:
            conexion = abrir_conexion()
            cursor = conexion.cursor()
            cursor.execute(
                """SELECT e.*,
                          d.nombre AS depto_nombre,
                          d.codigo AS depto_codigo,
                          d.gerente_id AS depto_gerente_id
                   FROM empleado e
                   LEFT JOIN departamento d ON e.departamento_id = d.id
                   ORDER BY e.id"""
            )
            return [self._mapear_fila(f) for f in cursor.fetchall()]
        except Exception as exc:
            raise RuntimeError("Error al listar empleados.") from exc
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
                f"""SELECT e.*,
                           d.nombre AS depto_nombre,
                           d.codigo AS depto_codigo,
                           d.gerente_id AS depto_gerente_id
                    FROM empleado e
                    LEFT JOIN departamento d ON e.departamento_id = d.id
                    WHERE e.id = {p}""",
                (empleado_id,),
            )
            fila = cursor.fetchone()
            return self._mapear_fila(fila) if fila else None
        except Exception as exc:
            raise RuntimeError("Error al buscar empleado.") from exc
        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()

    def actualizar(self, empleado: Empleado) -> bool:
        conexion = None
        cursor = None
        p = obtener_placeholder()
        depto_id = empleado.departamento.id if empleado.departamento else None
        fecha_str = (
            empleado.fecha_contrato.isoformat()
            if isinstance(empleado.fecha_contrato, date)
            else empleado.fecha_contrato
        )
        try:
            conexion = abrir_conexion()
            cursor = conexion.cursor()
            cursor.execute(
                f"""UPDATE empleado
                    SET nombre = {p}, correo = {p}, direccion = {p}, telefono = {p},
                        fecha_contrato = {p}, salario = {p}, competencia = {p},
                        departamento_id = {p}, rol = {p}
                    WHERE id = {p}""",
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
                    empleado.id,
                ),
            )
            conexion.commit()
            return cursor.rowcount > 0
        except Exception as exc:
            if conexion:
                conexion.rollback()
            raise RuntimeError("No se pudo actualizar el empleado.") from exc
        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()

    def eliminar(self, empleado_id: int) -> bool:
        conexion = None
        cursor = None
        p = obtener_placeholder()
        try:
            conexion = abrir_conexion()
            cursor = conexion.cursor()
            cursor.execute(f"DELETE FROM empleado WHERE id = {p}", (empleado_id,))
            conexion.commit()
            return cursor.rowcount > 0
        except Exception as exc:
            if conexion:
                conexion.rollback()
            raise RuntimeError(
                "No se pudo eliminar el empleado (puede tener usuario o registros asociados)."
            ) from exc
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
                f"SELECT 1 FROM empleado_proyecto WHERE empleado_id = {p} AND proyecto_id = {p}",
                (empleado_id, proyecto_id),
            )
            if cursor.fetchone():
                return
            cursor.execute(
                f"INSERT INTO empleado_proyecto (empleado_id, proyecto_id) VALUES ({p}, {p})",
                (empleado_id, proyecto_id),
            )
            conexion.commit()
        except Exception as exc:
            if conexion:
                conexion.rollback()
            raise RuntimeError("No se pudo asignar el empleado al proyecto.") from exc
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
        except Exception as exc:
            raise RuntimeError("Error al verificar asignación de proyecto.") from exc
        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()