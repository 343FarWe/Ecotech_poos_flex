-- database/crear_esquema_mysql.sql
-- Esquema físico EcoTech Solutions (Unidad 4) para MySQL / MariaDB
CREATE DATABASE IF NOT EXISTS ecotech
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE ecotech;

CREATE TABLE IF NOT EXISTS departamento (
    id INT PRIMARY KEY AUTO_INCREMENT,
    nombre VARCHAR(80) NOT NULL UNIQUE,
    codigo VARCHAR(20) NOT NULL UNIQUE,
    gerente_id INT NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS empleado (
    id INT PRIMARY KEY AUTO_INCREMENT,
    nombre VARCHAR(80) NOT NULL,
    correo VARCHAR(150) NOT NULL UNIQUE,
    direccion VARCHAR(150),
    telefono VARCHAR(30),
    fecha_contrato DATE,
    salario DECIMAL(12, 2) NOT NULL DEFAULT 0,
    competencia VARCHAR(120),
    departamento_id INT NULL,
    rol VARCHAR(20) NOT NULL DEFAULT 'empleado',
    CHECK (salario >= 0),
    CHECK (rol IN ('admin', 'empleado')),
    FOREIGN KEY (departamento_id) REFERENCES departamento(id) ON DELETE SET NULL
) ENGINE=InnoDB;

-- Se agrega la FK gerente_id después de crear la tabla empleado
ALTER TABLE departamento
    ADD CONSTRAINT fk_departamento_gerente
    FOREIGN KEY (gerente_id) REFERENCES empleado(id) ON DELETE SET NULL;

CREATE TABLE IF NOT EXISTS proyecto (
    id INT PRIMARY KEY AUTO_INCREMENT,
    nombre VARCHAR(120) NOT NULL UNIQUE,
    descripcion TEXT,
    fecha_inicio DATE NOT NULL,
    estado VARCHAR(20) NOT NULL DEFAULT 'activo',
    ubicacion VARCHAR(100),
    pais VARCHAR(80),
    fecha_cierre DATE,
    CHECK (estado IN ('activo', 'cerrado'))
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS empleado_proyecto (
    empleado_id INT NOT NULL,
    proyecto_id INT NOT NULL,
    PRIMARY KEY (empleado_id, proyecto_id),
    FOREIGN KEY (empleado_id) REFERENCES empleado(id) ON DELETE CASCADE,
    FOREIGN KEY (proyecto_id) REFERENCES proyecto(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS registro_tiempo (
    id INT PRIMARY KEY AUTO_INCREMENT,
    empleado_id INT NOT NULL,
    proyecto_id INT NOT NULL,
    fecha DATE NOT NULL,
    horas DECIMAL(5, 2) NOT NULL,
    descripcion VARCHAR(255) DEFAULT '',
    estado VARCHAR(20) NOT NULL DEFAULT 'pendiente',
    motivo_rechazo VARCHAR(255),
    revisado_por VARCHAR(80),
    fecha_revision DATE,
    CHECK (horas > 0 AND horas <= 24),
    CHECK (estado IN ('pendiente', 'aprobado', 'rechazado')),
    FOREIGN KEY (empleado_id) REFERENCES empleado(id) ON DELETE CASCADE,
    FOREIGN KEY (proyecto_id) REFERENCES proyecto(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS usuario (
    id INT PRIMARY KEY AUTO_INCREMENT,
    username VARCHAR(50) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    rol VARCHAR(20) NOT NULL DEFAULT 'empleado',
    empleado_id INT UNIQUE,
    activo TINYINT(1) NOT NULL DEFAULT 1,
    CHECK (rol IN ('admin', 'empleado')),
    CHECK (activo IN (0, 1)),
    FOREIGN KEY (empleado_id) REFERENCES empleado(id) ON DELETE SET NULL
) ENGINE=InnoDB;