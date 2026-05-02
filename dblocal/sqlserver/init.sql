-- =============================================================================
-- SQL Server 2022 — Init script para el tenant aislado "acme"
-- Ejecutado por entrypoint.sh una vez que el servidor está disponible.
-- =============================================================================

-- Crear la base de datos "acme" si no existe
IF NOT EXISTS (SELECT name FROM sys.databases WHERE name = N'acme')
BEGIN
    CREATE DATABASE acme;
    PRINT '[init] Base de datos [acme] creada correctamente.';
END
ELSE
BEGIN
    PRINT '[init] La base de datos [acme] ya existe.';
END
GO

-- Usar la BD recién creada y configurar opciones recomendadas
USE acme;
GO

-- Alembic creará las tablas al correr las migraciones.
-- Aquí puedes añadir configuración inicial de SQL Server si la necesitas:
--
-- Ejemplo: habilitar snapshot isolation (recomendado para concurrencia)
ALTER DATABASE acme SET READ_COMMITTED_SNAPSHOT ON;
ALTER DATABASE acme SET ALLOW_SNAPSHOT_ISOLATION ON;
GO

PRINT '[init] Configuración de [acme] completada.';
GO
