# tests/test_unidad4.py
import sqlite3
import sys
from pathlib import Path
import pytest

SRC_DIR = Path(__file__).resolve().parent.parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from dominio.departamento import Departamento
from dominio.empleado import Empleado
from dominio.proyecto import Proyecto
from dominio.registro_tiempo import RegistroTiempo
from persistencia.crear_bd import crear_tablas
from persistencia.departamento_dao import DepartamentoDAO
from persistencia.semillas import cargar_semillas
from servicios.auth_service import AuthService
from servicios.ecotech_service import EcoTechService


@pytest.fixture
def entorno(tmp_path, monkeypatch):
    """Prepara una base SQLite temporal e independiente para cada prueba."""
    bd_test = tmp_path / "test_ecotech.db"
    monkeypatch.setenv("DB_ENGINE", "sqlite")
    monkeypatch.setenv("SQLITE_PATH", str(bd_test))
    monkeypatch.setenv("ADMIN_PASSWORD", "AdminTest123!")
    monkeypatch.setenv("DEMO_EMPLEADO_PASSWORD", "ClaveTest123!")

    assert crear_tablas() is True
    cargar_semillas()

    auth = AuthService()
    service = EcoTechService()
    admin = auth.iniciar_sesion("admin", "AdminTest123!")
    ana = auth.iniciar_sesion("anaperez", "ClaveTest123!")
    luis = auth.iniciar_sesion("luissoto", "ClaveTest123!")
    return {
        "auth": auth,
        "service": service,
        "admin": admin,
        "ana": ana,
        "luis": luis,
    }


def test_autenticacion_con_hash_y_credenciales_invalidas(entorno):
    auth = entorno["auth"]
    service = entorno["service"]
    admin = entorno["admin"]

    usuarios = service.listar_usuarios(admin)
    hash_admin = next(u.password_hash for u in usuarios if u.username == "admin")
    assert "AdminTest123!" not in hash_admin
    assert "$" in hash_admin

    with pytest.raises(PermissionError):
        auth.iniciar_sesion("admin", "ClaveIncorrecta")

    with pytest.raises(PermissionError):
        auth.iniciar_sesion("usuario_inexistente", "ClaveTest123!")


def test_inyeccion_sql_bloqueada_por_consultas_parametrizadas(entorno):
    auth = entorno["auth"]
    with pytest.raises(PermissionError):
        auth.iniciar_sesion("' OR '1'='1", "cualquier_clave")


def test_acceso_y_propietario_empleado_no_aprueba_ni_modifica_ajeno(entorno):
    s = entorno["service"]
    admin, ana, luis = entorno["admin"], entorno["ana"], entorno["luis"]

    rid_ana = s.registrar_horas(ana, 1, "2026-05-10", 4.0, "Instalación")

    with pytest.raises(PermissionError):
        s.aprobar_registro(ana, rid_ana)
    with pytest.raises(PermissionError):
        s.rechazar_registro(luis, rid_ana, "Intento indebido")

    s.rechazar_registro(admin, rid_ana, "Falta detalle de tarea")
    with pytest.raises(PermissionError):
        s.corregir_y_reenviar_registro(luis, rid_ana, horas=8.0)
    with pytest.raises(PermissionError):
        s.eliminar_registro(luis, rid_ana)

    reg = next(r for r in s.listar_mis_registros(ana) if r.id_registro == rid_ana)
    assert reg.horas == 4.0
    assert reg.estado == "rechazado"
    assert reg.motivo_rechazo == "Falta detalle de tarea"


def test_rechazo_exige_motivo_y_correccion_deja_pendiente(entorno):
    s = entorno["service"]
    admin, ana = entorno["admin"], entorno["ana"]

    rid = s.registrar_horas(ana, 1, "2026-05-11", 6.0, "Cableado")

    with pytest.raises(ValueError):
        s.rechazar_registro(admin, rid, "   ")

    s.rechazar_registro(admin, rid, "Corregir cantidad de horas")
    reg_rechazado = next(r for r in s.listar_mis_registros(ana) if r.id_registro == rid)
    assert reg_rechazado.estado == "rechazado"
    assert reg_rechazado.motivo_rechazo == "Corregir cantidad de horas"
    assert reg_rechazado.revisado_por == "admin"
    assert reg_rechazado.fecha_revision is not None

    s.corregir_y_reenviar_registro(ana, rid, horas=5.5, descripcion="Cableado inversores")
    reg_reenviado = next(r for r in s.listar_mis_registros(ana) if r.id_registro == rid)
    assert reg_reenviado.estado == "pendiente"
    assert reg_reenviado.horas == 5.5
    assert reg_reenviado.motivo_rechazo == "Corregir cantidad de horas"
    assert reg_reenviado.revisado_por == "admin"
    assert reg_reenviado.fecha_revision is not None


def test_registro_aprobado_no_se_modifica_ni_elimina_por_empleado(entorno):
    s = entorno["service"]
    admin, ana = entorno["admin"], entorno["ana"]

    rid = s.registrar_horas(ana, 1, "2026-05-12", 7.0, "Montaje")
    s.aprobar_registro(admin, rid)

    with pytest.raises(ValueError):
        s.corregir_y_reenviar_registro(ana, rid, horas=8.0)

    with pytest.raises(PermissionError):
        s.eliminar_registro(ana, rid)

    reg = next(r for r in s.listar_mis_registros(ana) if r.id_registro == rid)
    assert reg.estado == "aprobado"
    assert reg.horas == 7.0
    assert reg.revisado_por == "admin"
    assert reg.fecha_revision is not None


def test_proyecto_con_pendientes_no_se_puede_cerrar(entorno):
    s = entorno["service"]
    admin, ana = entorno["admin"], entorno["ana"]

    s.registrar_horas(ana, 1, "2026-05-13", 3.0, "Revisión inicial")

    with pytest.raises(PermissionError):
        s.cerrar_proyecto(ana, 1)

    with pytest.raises(ValueError):
        s.cerrar_proyecto(admin, 1)

    assert s.obtener_proyecto(1).estado == "activo"


def test_resumen_cierre_valido_y_recuperacion_tras_reinicio(entorno):
    s = entorno["service"]
    admin, ana, luis = entorno["admin"], entorno["ana"], entorno["luis"]

    assert s.resumen_horas_proyecto(admin, 1)["total_aprobado"] == 0.0

    r_ana_ok = s.registrar_horas(ana, 1, "2026-05-14", 6.0, "Paneles sector A")
    r_luis_ok = s.registrar_horas(luis, 1, "2026-05-14", 4.5, "Mantención")
    r_ana_rech = s.registrar_horas(ana, 1, "2026-05-15", 8.0, "Registro erróneo")

    s.aprobar_registro(admin, r_ana_ok)
    s.aprobar_registro(admin, r_luis_ok)
    s.rechazar_registro(admin, r_ana_rech, "Duplicado")

    s.cerrar_proyecto(admin, 1, fecha_cierre_str="2026-05-20")

    with pytest.raises(ValueError):
        s.registrar_horas(ana, 1, "2026-05-20", 2.0, "Fuera de plazo")
    with pytest.raises(ValueError):
        s.corregir_y_reenviar_registro(ana, r_ana_rech, horas=2.0)

    # Simula reinicio con nuevas instancias de servicio
    nuevo_servicio = EcoTechService()
    proyecto_rec = nuevo_servicio.obtener_proyecto(1)
    assert proyecto_rec.estado == "cerrado"
    assert str(proyecto_rec.fecha_cierre) == "2026-05-20"

    resumen = nuevo_servicio.resumen_horas_proyecto(admin, 1)
    assert resumen["total_aprobado"] == 10.5
    assert resumen["horas_por_empleado"] == {"Ana Pérez": 6.0, "Luis Soto": 4.5}

    regs_proyecto = nuevo_servicio.listar_registros_por_proyecto(admin, 1)
    assert len(regs_proyecto) == 3


def test_validacion_bidireccional_de_fechas_proyecto(entorno):
    s = entorno["service"]
    admin, ana = entorno["admin"], entorno["ana"]

    with pytest.raises(ValueError):
        s.registrar_horas(ana, 1, "2025-01-14", 4.0, "Fecha previa")

    s.registrar_horas(ana, 1, "2026-03-10", 4.0, "Trabajo válido")

    with pytest.raises(ValueError):
        s.actualizar_proyecto(admin, 1, fecha_inicio_str="2026-03-11")


def test_proteccion_ultimo_admin_y_reversion_usuario(entorno):
    s = entorno["service"]
    admin = entorno["admin"]

    with pytest.raises(ValueError):
        s.cambiar_rol_usuario(admin, admin.id, "empleado")

    with pytest.raises(ValueError):
        s.eliminar_usuario(admin, admin.id)

    total_antes = len(s.listar_empleados(admin))
    with pytest.raises(ValueError):
        s.crear_empleado_con_usuario(
            admin, "Duplicado", "dup@ecotech.cl", "anaperez", "ClaveTest123!"
        )
    assert len(s.listar_empleados(admin)) == total_antes


def test_semillas_idempotentes_y_dos_departamentos_con_gerente(entorno):
    s = entorno["service"]
    admin = entorno["admin"]

    deptos_antes = s.listar_departamentos()
    emps_antes = s.listar_empleados(admin)
    usrs_antes = s.listar_usuarios(admin)
    proys_antes = s.listar_proyectos(admin)

    assert len(deptos_antes) == 2
    assert all(d.gerente_id is not None for d in deptos_antes)

    segunda = cargar_semillas()
    assert segunda == {
        "departamentos": 0,
        "empleados": 0,
        "usuarios": 0,
        "proyectos": 0,
        "asignaciones": 0,
    }

    assert [d.id for d in s.listar_departamentos()] == [d.id for d in deptos_antes]
    assert [e.id for e in s.listar_empleados(admin)] == [e.id for e in emps_antes]
    assert [u.id for u in s.listar_usuarios(admin)] == [u.id for u in usrs_antes]
    assert [p.id for p in s.listar_proyectos(admin)] == [p.id for p in proys_antes]


def test_semillas_fallan_sin_claves_env(tmp_path, monkeypatch):
    bd_test = tmp_path / "sin_claves.db"
    monkeypatch.setenv("DB_ENGINE", "sqlite")
    monkeypatch.setenv("SQLITE_PATH", str(bd_test))
    monkeypatch.delenv("ADMIN_PASSWORD", raising=False)
    monkeypatch.delenv("DEMO_EMPLEADO_PASSWORD", raising=False)

    assert crear_tablas() is True
    with pytest.raises(ValueError):
        cargar_semillas()


@pytest.mark.parametrize("valor_invalido", [True, False, float("nan"), float("inf"), float("-inf"), -1])
def test_empleado_salario_rechaza_bool_nan_inf_y_negativo(valor_invalido):
    with pytest.raises(ValueError):
        Empleado(nombre="Prueba", correo="prueba@ecotech.cl", salario=valor_invalido)


@pytest.mark.parametrize("valor_invalido", [True, False, float("nan"), float("inf"), float("-inf"), 0, -2, 24.5])
def test_registro_tiempo_horas_rechaza_bool_nan_inf_y_rango_invalido(valor_invalido):
    proyecto = Proyecto(nombre="Proyecto Demo", fecha_inicio="2026-01-01")
    with pytest.raises(ValueError):
        RegistroTiempo(proyecto=proyecto, fecha="2026-01-10", horas=valor_invalido)


def test_departamento_dao_persiste_gerente_id(entorno):
    dao = DepartamentoDAO()
    nuevo = Departamento(nombre="Innovación", codigo="IN01", gerente_id=entorno["ana"].empleado_id)
    depto_id = dao.crear(nuevo)

    recuperado = dao.obtener_por_id(depto_id)
    assert recuperado is not None
    assert recuperado.gerente_id == entorno["ana"].empleado_id

    recuperado.gerente_id = entorno["luis"].empleado_id
    assert dao.actualizar(recuperado) is True
    assert dao.obtener_por_id(depto_id).gerente_id == entorno["luis"].empleado_id

    with pytest.raises(ValueError):
        Departamento(nombre="Mal", codigo="ML01", gerente_id=True)


def test_crear_tablas_migra_departamento_sin_gerente_id(tmp_path, monkeypatch):
    bd_antigua = tmp_path / "antigua.db"
    con = sqlite3.connect(str(bd_antigua))
    con.execute(
        "CREATE TABLE departamento (id INTEGER PRIMARY KEY AUTOINCREMENT, nombre TEXT NOT NULL UNIQUE, codigo TEXT NOT NULL UNIQUE);"
    )
    con.execute("INSERT INTO departamento (nombre, codigo) VALUES ('Energía Solar', 'ES01');")
    con.commit()
    con.close()

    monkeypatch.setenv("DB_ENGINE", "sqlite")
    monkeypatch.setenv("SQLITE_PATH", str(bd_antigua))
    monkeypatch.setenv("ADMIN_PASSWORD", "AdminTest123!")
    monkeypatch.setenv("DEMO_EMPLEADO_PASSWORD", "ClaveTest123!")

    assert crear_tablas() is True
    resumen = cargar_semillas()
    assert resumen["departamentos"] == 1  # Solo agrega OP01; ES01 se reutiliza

    depto_es = DepartamentoDAO().obtener_por_id(1)
    assert depto_es.codigo == "ES01"
    assert depto_es.gerente_id is not None