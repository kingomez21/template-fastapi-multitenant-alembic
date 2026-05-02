-- =============================================================================
-- PostgreSQL — Init script para shared_db
-- Se ejecuta automáticamente dentro de la BD "shared_db"
-- (definida por POSTGRES_DB=shared_db).
--
-- Crea los esquemas para los tenants con estrategia SCHEMA.
-- Alembic creará las tablas dentro de cada esquema al correr las migraciones.
-- =============================================================================

-- Esquema para el tenant "globex" (registrado en master MySQL)
CREATE SCHEMA IF NOT EXISTS tenant_globex;

-- Plantilla: añade un esquema por cada tenant nuevo con strategy='schema'.
-- Ejemplo:
--   CREATE SCHEMA IF NOT EXISTS tenant_initech;
--   CREATE SCHEMA IF NOT EXISTS tenant_umbrella;
