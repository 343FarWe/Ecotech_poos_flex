# EcoTech Solutions — Sistema de Gestión y Control de Horas (TI3021 · Unidad 4)

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Arquitectura](https://img.shields.io/badge/Arquitectura-POO%20por%20Capas-2E7D32)
![Base de Datos](https://img.shields.io/badge/BD-SQLite%20%7C%20MySQL%2FMariaDB-4479A1?logo=mysql&logoColor=white)
![Seguridad](https://img.shields.io/badge/Auth-PBKDF2--SHA256-6A1B9A)
![Pruebas](https://img.shields.io/badge/Tests-pytest%20(20%20funciones%20%7C%2032%20casos)-0A9EDC?logo=pytest&logoColor=white)

Aplicación de consola desarrollada en **Python** bajo una arquitectura **orientada a objetos separada en capas** (`dominio`, `persistencia`, `servicios` y `presentacion`), con soporte intercambiable para **SQLite** y **MySQL/MariaDB**.

El sistema gestiona departamentos (con gerente asignado), empleados, cuentas con autenticación segura, proyectos, asignaciones y el **ciclo completo de registro, revisión, rechazo, corrección y cierre de horas trabajadas**, además de consumir **APIs externas de clima e indicadores económicos con respaldo automático (fallback)**.

---

## Tabla de contenidos

1. [Resumen de evolución y mejoras clave](#1-resumen-de-evolución-y-mejoras-clave)
2. [Arquitectura por capas](#2-arquitectura-por-capas)
3. [Estructura del proyecto](#3-estructura-del-proyecto)
4. [Modelo de datos y scripts SQL](#4-modelo-de-datos-y-scripts-sql)
5. [Reglas de negocio y ciclo de vida](#5-reglas-de-negocio-y-ciclo-de-vida)
6. [Funcionalidades por rol](#6-funcionalidades-por-rol)
7. [APIs externas y tolerancia a fallos](#7-apis-externas-y-tolerancia-a-fallos)
8. [Instalación y configuración (.env)](#8-instalación-y-configuración-env)
9. [Base de datos, migraciones y semillas idempotentes](#9-base-de-datos-migraciones-y-semillas-idempotentes)
10. [Ejecución de la aplicación](#10-ejecución-de-la-aplicación)
11. [Pruebas automatizadas](#11-pruebas-automatizadas)
12. [Seguridad y buenas prácticas](#12-seguridad-y-buenas-prácticas)
13. [Lista de verificación para entrega](#13-lista-de-verificación-para-entrega)

---

## 1. Resumen de evolución y mejoras clave

Esta versión consolida los requerimientos de la **Unidad 4** e incorpora mejoras de mantenibilidad, integridad de datos y seguridad:

| Área | Antes | Versión actual |
| :--- | :--- | :--- |
| **Carga de datos iniciales** | Contraseñas de demo fijas en código y acopladas a `crear_bd.py` | Módulo dedicado `src/persistencia/semillas.py`, **idempotente**, sin IDs asumidos y con claves leídas desde `.env` (`ADMIN_PASSWORD`, `DEMO_EMPLEADO_PASSWORD`) |
| **Relación Departamento–Gerente** | Sin columna `gerente_id` | `gerente_id` implementado de punta a punta en `Departamento`, `DepartamentoDAO`, `crear_bd.py`, `semillas.py` y los scripts `database/*.sql` |
| **Migración de bases antiguas** | Riesgo de fallo al abrir un `ecotech.db` previo | `_asegurar_columna_gerente_id()` detecta y agrega `gerente_id` (y la FK `fk_departamento_gerente` en MySQL) sin borrar registros existentes |
| **Scripts SQL independientes** | Solo DDL embebido en Python | Scripts físicos listos para ejecución manual en `database/crear_esquema_sqlite.sql` y `database/crear_esquema_mysql.sql` |
| **Creación automática en MySQL** | Requería crear la BD manualmente | `asegurar_base_mysql()` valida `DB_NAME` y ejecuta `CREATE DATABASE IF NOT EXISTS` en MySQL/MariaDB |
| **Validaciones numéricas estrictas** | Posible ingreso de `bool`, `NaN` o `inf` | `Empleado.salario`, `RegistroTiempo.horas` y `Departamento.gerente_id` rechazan booleanos, `NaN`, infinitos y valores fuera de rango |
| **Arranque defensivo** | Excepciones sin controlar en carga inicial | `src/main.py` captura `ValueError` de configuración y errores de BD mostrando mensajes claros sin exponer trazas internas ni credenciales |
| **Cobertura de pruebas** | 9 pruebas base de negocio + 5 de APIs | **20 funciones de prueba (32 casos con `parametrize`)** cubriendo idempotencia, `.env` faltante, migración, `gerente_id` y casos borde numéricos |

---

## 2. Arquitectura por capas

Cada capa tiene una responsabilidad acotada y se comunica únicamente con la capa correspondiente:

```text
                           ┌──────────────────────────┐
                           │       src/main.py        │
                           │  Bootstrap, migraciones, │
                           │   semillas y bucle CLI   │
                           └────────────┬─────────────┘
                                        ▼
                           ┌──────────────────────────┐
                           │   src/presentacion/      │
                           │         menus.py         │
                           │  Login, submenús por rol │
                           └────────────┬─────────────┘
                                        ▼
        ┌───────────────────────────────┴───────────────────────────────┐
        ▼                                                               ▼
┌──────────────────────────────┐                        ┌──────────────────────────────┐
│        src/servicios/        │                        │        src/servicios/        │
│ auth_service.py              │                        │   api_externa_service.py     │
│ ecotech_service.py           │                        │  Clima + Indicadores (HTTP)  │
└──────────────┬───────────────┘                        └──────────────┬───────────────┘
               ▼                                                       ▼
┌──────────────────────────────┐                        ┌──────────────────────────────┐
│      src/persistencia/       │                        │   APIs Externas + Fallback   │
│  conexion.py · crear_bd.py   │                        │  Open-Meteo  ──►  wttr.in    │
│  semillas.py · *_dao.py      │                        │  Boostr API  ──► mindicador  │
└──────────────┬───────────────┘                        └──────────────────────────────┘
               ▼
┌──────────────────────────────┐
│    SQLite  /  MySQL-MariaDB  │
│  (definido en .env)          │
└──────────────────────────────┘

      ═══════════════════  Capas transversales  ═══════════════════
      src/dominio/: Departamento · Empleado · Proyecto ·
                    RegistroTiempo · Usuario (entidades, validaciones
                    y reglas de negocio puras)
```

| Capa | Archivos | Responsabilidad |
| :--- | :--- | :--- |
| **Dominio** | `departamento.py`, `empleado.py`, `proyecto.py`, `registro_tiempo.py`, `usuario.py` | Entidades, invariantes de negocio, validaciones de tipo/rango/formato, hashing PBKDF2-SHA256 y reglas de estado. |
| **Persistencia** | `conexion.py`, `crear_bd.py`, `semillas.py`, `departamento_dao.py`, `empleado_dao.py`, `proyecto_dao.py`, `registro_tiempo_dao.py`, `usuario_dao.py` | Conexión dual SQLite/MySQL, consultas parametrizadas (`?` / `%s`), DDL/migraciones, semillas idempotentes y patrón DAO. |
| **Servicios** | `auth_service.py`, `ecotech_service.py`, `api_externa_service.py` | Orquestación de casos de uso, autorización por rol/propiedad, validaciones cruzadas entre entidades, reversión manual ante fallos y consumo HTTP con respaldo. |
| **Presentación** | `menus.py` | Interfaz de consola, lectura validada de entradas, confirmación de acciones críticas y menús diferenciados para `admin` y `empleado`. |
| **SQL externo** | `database/crear_esquema_sqlite.sql`, `database/crear_esquema_mysql.sql` | Definición física reproducible del esquema para SQLite y MySQL/MariaDB. |

---

## 3. Estructura del proyecto

```text
Ecotech_poos_flex/
├── database/
│   ├── crear_esquema_mysql.sql          # Script DDL manual para MySQL / MariaDB
│   └── crear_esquema_sqlite.sql         # Script DDL manual para SQLite
├── documento/
│   ├── diagrama_UML.drawio              # Modelado UML del sistema
│   ├── comandos git.txt                 # Apuntes de flujo Git
│   └── jira/                            # Evidencias de backlog y sprints
├── src/
│   ├── dominio/
│   │   ├── departamento.py              # Entidad Departamento (incluye gerente_id)
│   │   ├── empleado.py                  # Entidad Empleado (salario finito >= 0)
│   │   ├── proyecto.py                  # Entidad Proyecto (cierre y resumen horas)
│   │   ├── registro_tiempo.py           # Entidad RegistroTiempo (flujo de revisión)
│   │   └── usuario.py                   # Entidad Usuario (PBKDF2-SHA256 y RBAC)
│   ├── persistencia/
│   │   ├── conexion.py                  # Factoría de conexión SQLite / MySQL (.env)
│   │   ├── crear_bd.py                  # Creación de BD/tablas y migración automática
│   │   ├── semillas.py                  # Semillas idempotentes con claves desde .env
│   │   ├── departamento_dao.py          # CRUD Departamento (incluye gerente_id)
│   │   ├── empleado_dao.py              # CRUD Empleado y asignaciones a proyecto
│   │   ├── proyecto_dao.py              # CRUD Proyecto y cambio de estado/cierre
│   │   ├── registro_tiempo_dao.py       # CRUD y filtros de registros de tiempo
│   │   └── usuario_dao.py               # CRUD Usuario y cambio de rol
│   ├── servicios/
│   │   ├── api_externa_service.py       # Clima e indicadores con fallback automático
│   │   ├── auth_service.py              # Inicio de sesión y verificación de credenciales
│   │   └── ecotech_service.py           # Reglas de aplicación, RBAC y validaciones cruzadas
│   ├── presentacion/
│   │   └── menus.py                     # Menús interactivos Admin y Empleado
│   └── main.py                          # Punto de entrada principal
├── tests/
│   ├── test_apis.py                     # Pruebas unitarias con mocks para APIs y fallbacks
│   └── test_unidad4.py                  # Pruebas de seguridad, negocio, migración y semillas
├── .env.example                         # Plantilla de configuración sin secretos
├── .gitignore                           # Exclusiones de entorno, caché y secretos
├── requirements.txt                     # Dependencias del proyecto
└── README.md
```

> **Nota:** Archivos locales como `.env`, `ecotech.db`, `.venv/`, `__pycache__/` y `.pytest_cache/` no deben subirse a GitHub.

---

## 4. Modelo de datos y scripts SQL

El esquema relacional consta de **6 tablas** con integridad referencial activada (`PRAGMA foreign_keys = ON` en SQLite; motor `InnoDB` en MySQL/MariaDB):

| Tabla | Clave primaria | Relaciones / Claves foráneas | Restricciones clave |
| :--- | :--- | :--- | :--- |
| `departamento` | `id` | `gerente_id → empleado(id)` (`ON DELETE SET NULL`) | `nombre UNIQUE`, `codigo UNIQUE` |
| `empleado` | `id` | `departamento_id → departamento(id)` (`ON DELETE SET NULL`) | `correo UNIQUE`, `rol IN ('admin', 'empleado')`, `salario >= 0`\* |
| `proyecto` | `id` | — | `nombre UNIQUE`, `estado IN ('activo', 'cerrado')` |
| `empleado_proyecto` | `(empleado_id, proyecto_id)` | `empleado_id → empleado(id)`, `proyecto_id → proyecto(id)` (`ON DELETE CASCADE`) | Relación N:M sin duplicados |
| `registro_tiempo` | `id` | `empleado_id → empleado(id)`, `proyecto_id → proyecto(id)` (`ON DELETE CASCADE`) | `horas > 0 AND horas <= 24`, `estado IN ('pendiente', 'aprobado', 'rechazado')` |
| `usuario` | `id` | `empleado_id → empleado(id)` (`ON DELETE SET NULL`, `UNIQUE`) | `username UNIQUE`, `rol IN ('admin', 'empleado')`, `activo IN (0, 1)`\* |

*\* Las restricciones `CHECK (salario >= 0)` y `CHECK (activo IN (0, 1))` están declaradas en los scripts de `database/` y reforzadas en la capa de dominio (`Empleado` y `Usuario`).*

**Manejo de la referencia circular (`departamento.gerente_id` ↔ `empleado.departamento_id`):**
* En `database/crear_esquema_mysql.sql`, la tabla `departamento` se crea primero sin la FK y luego se agrega `fk_departamento_gerente` con `ALTER TABLE` una vez que existe `empleado`.
* En `src/persistencia/crear_bd.py`, `_asegurar_columna_gerente_id()` garantiza tanto la columna como la FK en instalaciones nuevas o actualizadas.
* En `src/persistencia/semillas.py`, primero se insertan departamentos, luego empleados y finalmente se actualiza `gerente_id` solo si aún está en `NULL`.

---

## 5. Reglas de negocio y ciclo de vida

### Flujo de estados de un `RegistroTiempo`

```text
  Empleado asignado registra horas (proyecto activo)
                        │
                        ▼
                 ┌─────────────┐
                 │  pendiente  │◄──────────────────────────────┐
                 └──────┬──────┘                               │
          Admin revisa  │                                      │
          ┌─────────────┴─────────────┐                        │
          ▼                           ▼                        │
   ┌─────────────┐             ┌─────────────┐                 │
   │  aprobado   │             │  rechazado  │                 │
   │ (inmutable  │             │  (motivo    │─────────────────┘
   │ p/empleado) │             │ obligatorio)│  Empleado corrige y
   └─────────────┘             └─────────────┘  reenvía (conserva la
                                                última decisión)
```

### Invariantes principales garantizadas

* **Registro aprobado inmutable:** un registro aprobado no se corrige ni se elimina, ni por el empleado ni por el administrador; conserva su decisión, responsable y fecha.
* **Reenvío conserva la última decisión:** al corregir y reenviar un rechazado, el registro vuelve a `pendiente` pero mantiene motivo, `revisado_por` y `fecha_revision` hasta una nueva revisión.
* **Proyecto cerrado = solo lectura:** al cerrar un proyecto (`estado = 'cerrado'`), quedan bloqueadas nuevas cargas, correcciones, revisiones y eliminaciones de registros asociados.
* **Condición de cierre:** solo un `admin` puede cerrar un proyecto y **únicamente si no existen registros en estado `'pendiente'`**. La `fecha_cierre` tampoco puede ser anterior al último registro cargado.
* **Resumen confiable:** `calcular_resumen_horas()` suma exclusivamente registros con estado `'aprobado'`, agrupando por empleado (`0.0` si no hay aprobaciones).
* **Coherencia bidireccional de fechas:** no se aceptan registros previos a `fecha_inicio` ni posteriores a `fecha_cierre`, y tampoco se permite editar las fechas del proyecto si dejarían registros históricos fuera de rango.
* **Propiedad y control de acceso:** un empleado solo puede consultar su perfil, ver sus proyectos asignados y gestionar sus propios registros (`pendiente` o `rechazado`). No puede aprobar, rechazar ni modificar registros ajenos. Ni siquiera el administrador corrige registros de otro empleado: la corrección y el reenvío son exclusivos del propietario.
* **Protección del último administrador y atomicidad lógica:** no es posible degradar ni eliminar la última cuenta `admin` ni eliminarse a sí mismo en sesión. Al crear un empleado con su usuario, las credenciales se validan antes de insertar y, si falla la creación de `usuario`, se revierte el alta de `empleado`.
* **Higiene numérica estricta:** `salario` y `horas` rechazan `True`/`False` (subclases de `int` en Python), `float('nan')`, `float('inf')` y `float('-inf')`; `gerente_id` solo acepta enteros positivos o `None`.

---

## 6. Funcionalidades por rol

| Módulo | Administrador (`admin`) | Empleado (`empleado`) |
| :--- | :--- | :--- |
| **Departamentos** | Listar, crear, actualizar y eliminar (CRUD completo) | — *(solo ve el suyo en su perfil)* |
| **Empleados** | Listar, ver detalle, crear empleado + usuario, actualizar y eliminar | Ver **mi perfil personal** |
| **Usuarios** | Listar, cambiar rol y eliminar (protegiendo el último `admin` y la sesión activa) | — |
| **Proyectos y asignaciones** | Listar, crear, actualizar, asignar empleado, cerrar, ver resumen de horas aprobadas y eliminar | Ver **mis proyectos asignados** |
| **Registros de tiempo** | Revisar pendientes (aprobar / rechazar con motivo), listar todos, listar por proyecto y eliminar en proyectos activos | Ver mis registros y motivos de rechazo, registrar nuevas horas, corregir y reenviar rechazados, eliminar propios (`pendiente` o `rechazado`) |
| **APIs externas** | Consultar clima e indicadores económicos (UF / Dólar / Euro) | Consultar clima e indicadores económicos (UF / Dólar / Euro) |

---

## 7. APIs externas y tolerancia a fallos

`src/servicios/api_externa_service.py` encapsula las llamadas HTTP con **timeout `(3, 5)` segundos** (conexión, lectura), validación de código HTTP (`200`), verificación de valores numéricos finitos en rangos razonables y degradación elegante (`{"ok": False, "mensaje": ...}`) para no interrumpir la consola sin conexión.

| Servicio | API primaria | API de respaldo (fallback) | Detalles |
| :--- | :--- | :--- | :--- |
| **Clima actual** | **Open-Meteo** (`api.open-meteo.com`) | **wttr.in** (`?format=j1`) | Coordenadas integradas para 13 ciudades de Chile (Arica, Iquique, Antofagasta, Copiapó, La Serena, Coquimbo, Valparaíso, Viña del Mar, Santiago, Concepción, Temuco, Puerto Montt, Punta Arenas) con normalización de tildes; admite ingreso manual de latitud/longitud. Traduce códigos WMO al español. |
| **Indicadores económicos** | **Boostr API** (`api.boostr.cl`) | **mindicador.cl** (`mindicador.cl/api/{ind}`) | Consulta **UF**, **Dólar** y **Euro**, redondeados a 2 decimales junto con su fecha de vigencia. También expone `consultar_dolar_clp()`. |

---

## 8. Instalación y configuración (`.env`)

### Requisitos previos

* **Python 3.10 o superior** (el código utiliza anotaciones de tipo con unión `|`).
* `pip` y `venv`.
* *(Opcional)* Servidor **MySQL / MariaDB** si deseas cambiar `DB_ENGINE=mysql`.

### Paso 1: Entorno virtual e instalación de dependencias

```bash
python -m venv .venv

# Windows (Git Bash)
source .venv/Scripts/activate

# Windows (PowerShell)
.venv\Scripts\Activate.ps1

# Linux / macOS
source .venv/bin/activate

pip install -r requirements.txt
```

Dependencias declaradas en `requirements.txt`: `python-dotenv==1.2.4`, `PyMySQL==1.2.4`, `requests` y `pytest`.

### Paso 2: Crear el archivo `.env` local

Copia `.env.example` como `.env` y asigna tus contraseñas locales (mínimo **6 caracteres**):

```bash
cp .env.example .env
```

```env
# Motor de base de datos: sqlite o mysql
DB_ENGINE=sqlite

# SQLite (ruta relativa a la raíz del proyecto o absoluta)
SQLITE_PATH=ecotech.db

# MySQL / MariaDB (solo si DB_ENGINE=mysql)
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=
DB_NAME=ecotech

# Claves iniciales para las semillas (solo en tu .env local)
ADMIN_PASSWORD=TuClaveAdminSegura123!
DEMO_EMPLEADO_PASSWORD=TuClaveEmpleadoSegura123!
```

| Variable | Uso | Valor por defecto en código |
| :--- | :--- | :--- |
| `DB_ENGINE` | Motor activo (`sqlite` o `mysql`) | `sqlite` |
| `SQLITE_PATH` | Archivo de BD cuando `DB_ENGINE=sqlite` | `DB_NAME` o `ecotech.db` |
| `DB_HOST` / `DB_PORT` | Host y puerto de MySQL/MariaDB | `localhost` / `3306` |
| `DB_USER` / `DB_PASSWORD` | Credenciales de MySQL/MariaDB | `root` / `""` |
| `DB_NAME` | Nombre de base de datos MySQL (alfanumérico y `_`) | `ecotech` |
| `ADMIN_PASSWORD` | Clave inicial del usuario semilla `admin` | *(obligatoria si no existe `admin`)* |
| `DEMO_EMPLEADO_PASSWORD` | Clave inicial de `anaperez` y `luissoto` | *(obligatoria si faltan esas cuentas)* |

---

## 9. Base de datos, migraciones y semillas idempotentes

### Inicialización y prueba de idempotencia

Puedes preparar el esquema y verificar que las semillas **no duplican ni borran registros** ejecutando desde la raíz:

```bash
python src/persistencia/crear_bd.py
python src/persistencia/semillas.py
python src/persistencia/semillas.py
```

En la **segunda ejecución**, `semillas.py` reutiliza todo por clave natural (`codigo`, `correo`, `username`, `nombre`) e imprime:

```text
Semillas cargadas: {'departamentos': 0, 'empleados': 0, 'usuarios': 0, 'proyectos': 0, 'asignaciones': 0}
```

### Ejecución manual de los scripts SQL *(alternativa opcional)*

```bash
# SQLite
sqlite3 ecotech.db < database/crear_esquema_sqlite.sql

# MySQL / MariaDB
mysql -u root -p < database/crear_esquema_mysql.sql
```

### Datos semilla generados

| Tipo | Registros | Detalle / origen de clave |
| :--- | :--- | :--- |
| **Departamentos** | `Energía Solar` (`ES01`), `Operaciones` (`OP01`) | Gerentes vinculados automáticamente (`admin@ecotech.cl` y `ana.perez@ecotech.cl`) |
| **Empleados** | Javier Admin, Ana Pérez, Luis Soto | Asociados a `ES01` / `OP01` |
| **Usuarios** | `admin` (`admin`), `anaperez` (`empleado`), `luissoto` (`empleado`) | Contraseñas tomadas de `ADMIN_PASSWORD` y `DEMO_EMPLEADO_PASSWORD` (almacenadas solo como hash) |
| **Proyecto** | `Planta Solar Norte` (`activo`, Antofagasta, Chile) | Con `Ana Pérez` y `Luis Soto` asignados |

> **Comportamiento inteligente:** si una cuenta semilla ya existe en la BD, `semillas.py` no exige ni sobrescribe su contraseña.

---

## 10. Ejecución de la aplicación

Desde la raíz del proyecto y con el entorno virtual activo:

```bash
python src/main.py
```

Al arrancar, `main.py` ejecuta en orden:
1. `crear_tablas()` — prepara la BD/tablas y migra esquemas antiguos si hace falta.
2. `cargar_semillas()` — agrega únicamente los registros semilla faltantes (captura errores de `.env` o BD de forma segura).
3. `solicitar_login(auth_service)` — redirige automáticamente a `menu_admin()` o `menu_empleado()` según el rol, permitiendo cambiar de usuario al cerrar sesión o salir limpiamente con `Ctrl+C`.

---

## 11. Pruebas automatizadas

Ejecuta la suite completa desde la raíz del proyecto:

```bash
pytest -v
```

Las pruebas usan bases SQLite **temporales e independientes** (`tmp_path`), variables de entorno aisladas (`monkeypatch`) y **mocks** de `requests.get`, por lo que nunca alteran tu `ecotech.db` ni tu servidor MySQL ni dependen de Internet.

| Archivo | Funciones / Casos | Qué verifica |
| :--- | :---: | :--- |
| `tests/test_unidad4.py` | 15 / **27** | Hash PBKDF2-SHA256, bloqueo de inyección SQL, control de acceso y propiedad, rechazo con motivo obligatorio, corrección/reenvío, inmutabilidad de aprobados, cierre de proyecto y resumen tras reinicio, validación bidireccional de fechas, protección del último admin y reversión de usuario, **semillas idempotentes**, fallo controlado sin claves `.env`, rechazo de `bool`/`NaN`/`inf`/negativos en `salario` y `horas` (14 casos parametrizados), persistencia de `gerente_id` en `DepartamentoDAO` y **migración de tabla antigua sin `gerente_id`**. |
| `tests/test_apis.py` | 5 / **5** | Open-Meteo como fuente primaria, fallback a `wttr.in` ante timeout, error total de red sin caída, Boostr como fuente primaria y fallback a `mindicador.cl` ante HTTP 500. |
| **Total** | **20 funciones / 32 casos** | Cobertura integral de dominio, persistencia, servicios y APIs externas. |

---

## 12. Seguridad y buenas prácticas

* **Hashing robusto de contraseñas:** `PBKDF2-SHA256` con `100_000` iteraciones, *salt* aleatorio único (`secrets.token_hex(16)`) en formato `salt$hash_hex` y comparación en tiempo constante (`hmac.compare_digest`).
* **Prevención de SQL Injection:** todas las consultas usan placeholders parametrizados (`?` en SQLite, `%s` en MySQL) obtenidos mediante `obtener_placeholder()`.
* **Validación de `DB_NAME`:** antes de ejecutar `CREATE DATABASE IF NOT EXISTS` en MySQL, `asegurar_base_mysql()` restringe el nombre al patrón `^[A-Za-z0-9_]+$`.
* **Gestión de secretos:** ninguna contraseña real reside en el código fuente ni en los seeds; el arranque en `main.py` y los DAO no exponen trazas técnicas sensibles al usuario final.
* **Autorización en capas:** los permisos por rol y la propiedad de los registros se validan tanto en `servicios` como en `dominio`, no solo ocultando opciones del menú.

---

## 13. Lista de verificación para entrega

Antes de subir a GitHub o generar el `.zip` de entrega, confirma que:

* [ ] `.env`, `ecotech.db`, `.venv/`, `__pycache__/` y `.pytest_cache/` **no** estén incluidos.
* [ ] `.env.example` conserve `ADMIN_PASSWORD=` y `DEMO_EMPLEADO_PASSWORD=` vacíos.
* [ ] `python src/persistencia/semillas.py` corrido dos veces devuelva todos los contadores en `0` en la segunda ejecución.
* [ ] `pytest -v` finalice con **32 pruebas aprobadas** (`32 passed`).
* [ ] `database/crear_esquema_sqlite.sql` y `database/crear_esquema_mysql.sql` estén ubicados en `database/` en la raíz del proyecto.