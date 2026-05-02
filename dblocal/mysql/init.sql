-- =============================================================================
-- MySQL — Init script para master_db
-- Se ejecuta automáticamente al crear el contenedor por primera vez.
--
-- La BD "master_db" ya fue creada por la variable MYSQL_DATABASE.
-- Este script crea la tabla tenants y carga datos de ejemplo.
-- =============================================================================

USE master_db;

-- -----------------------------------------------------------------------------
-- Tabla tenants — fuente de verdad del sistema multitenant.
--
-- Columnas por estrategia:
--   SCHEMA      → schema_name (nombre del esquema en shared_db PostgreSQL)
--   ISOLATED_DB → db_async_url y db_sync_url (URLs completas de conexión;
--                 soportan cualquier motor: PostgreSQL, SQL Server, etc.)
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS tenants (
    id           INT          NOT NULL AUTO_INCREMENT PRIMARY KEY,
    slug         VARCHAR(100) NOT NULL UNIQUE
                              COMMENT 'Identificador único del tenant (p.ej. acme)',
    name         VARCHAR(255) NOT NULL
                              COMMENT 'Nombre descriptivo del cliente',
    strategy     ENUM('schema', 'isolated_db') NOT NULL
                              COMMENT 'Estrategia de aislamiento',

    -- Estrategia SCHEMA (PostgreSQL compartida)
    schema_name  VARCHAR(100) NULL
                              COMMENT 'Esquema dentro de shared_db (solo strategy=schema)',

    -- Estrategia ISOLATED_DB (URL completa — soporta cualquier motor SQL)
    db_async_url TEXT         NULL
                              COMMENT 'URL async para SQLAlchemy (asyncpg, aioodbc, etc.)',
    db_sync_url  TEXT         NULL
                              COMMENT 'URL síncrona para Alembic (psycopg2, pyodbc, etc.)',

    -- Auditoría
    is_active    TINYINT(1)   NOT NULL DEFAULT 1
                              COMMENT '0 = tenant inactivo; ignorado en resolución y migraciones',
    created_at   DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP

) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- -----------------------------------------------------------------------------
-- Datos de ejemplo
--
-- globex → estrategia SCHEMA en postgres_shared (host interno Docker)
-- acme   → estrategia ISOLATED_DB en SQL Server (host interno Docker)
--
-- NOTA: los hosts son nombres de servicio Docker (resolución interna).
--       Para conectar desde el host (fuera de Docker) usa "localhost".
-- -----------------------------------------------------------------------------
-- INSERT INTO tenants (slug, name, strategy, schema_name, db_async_url, db_sync_url)
-- VALUES
-- (
--     'globex',
--     'Globex Corporation',
--     'schema',
--     'tenant_globex',   -- esquema creado en postgres/init.sql
--     NULL,
--     NULL
-- ),
-- (
--     'acme',
--     'Acme Corp',
--     'isolated_db',
--     NULL,
--     -- El app corre en el host: usa "localhost" (puerto publicado por Docker).
--     -- Nota: "#" en la contraseña debe codificarse como "%23" en la URL.
--     'mssql+aioodbc://sa:MultiT3nant%232024@localhost:1433/acme?driver=ODBC+Driver+18+for+SQL+Server&TrustServerCertificate=yes&async_fallback=True',
--     'mssql+pyodbc://sa:MultiT3nant%232024@localhost:1433/acme?driver=ODBC+Driver+18+for+SQL+Server&TrustServerCertificate=yes'
-- );
