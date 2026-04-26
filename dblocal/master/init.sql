-- =============================================================================
-- Master DB init script
-- Se ejecuta automáticamente al crear el contenedor por primera vez.
-- =============================================================================

-- 1. Crear la base de datos de la aplicación
CREATE DATABASE appname;

-- 2. Conectarse a ella y crear el schema
\c appname

-- 3. Tabla de tenants
CREATE TABLE IF NOT EXISTS tenant (
    id         SERIAL       PRIMARY KEY,
    slug       VARCHAR(100) NOT NULL UNIQUE,
    name       VARCHAR(255) NOT NULL,
    async_url  TEXT         NOT NULL,
    sync_url   TEXT         NOT NULL,
    is_active  BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

-- 4. Datos de ejemplo — ajusta hosts/puertos según tu entorno
--    Dentro de Docker usa el nombre del servicio como host.
--    Desde el host usa localhost con el puerto mapeado.
INSERT INTO tenant (slug, name, async_url, sync_url) VALUES
(
    'acme',
    'Acme Corp',
    'postgresql+asyncpg://postgres:postgres@localhost:5432/tenant_acme',
    'postgresql+psycopg2://postgres:postgres@localhost:5432/tenant_acme'
),
(
    'globex',
    'Globex Corporation',
    'postgresql+asyncpg://postgres:postgres@localhost:5432/tenant_globex',
    'postgresql+psycopg2://postgres:postgres@localhost:5432/tenant_globex'
),
(
    'initech',
    'Initech',
    'mysql+aiomysql://root:root@localhost:3306/tenant_initech',
    'mysql+mysqlconnector://root:root@localhost:3306/tenant_initech'
);
