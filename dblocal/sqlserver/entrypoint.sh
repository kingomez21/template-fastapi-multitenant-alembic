#!/bin/bash
# =============================================================================
# entrypoint.sh — Arranque personalizado de SQL Server 2022
#
# Problema: la imagen oficial de SQL Server no tiene un mecanismo equivalente
# al docker-entrypoint-initdb.d de MySQL/PostgreSQL para ejecutar scripts SQL
# automáticamente. Este script resuelve eso:
#
#   1. Arranca sqlservr en segundo plano.
#   2. Espera hasta que el servidor esté listo para aceptar conexiones.
#   3. Ejecuta /docker-entrypoint-initdb.d/init.sql (crea la BD "acme").
#   4. Pasa al foreground para que Docker monitoree el proceso.
# =============================================================================

set -e

SQLCMD="/opt/mssql-tools18/bin/sqlcmd"
INIT_SCRIPT="/docker-entrypoint-initdb.d/init.sql"
MAX_RETRIES=60
RETRY_INTERVAL=2

# La contraseña viene de la variable de entorno SA_PASSWORD (set en compose)
: "${SA_PASSWORD:?La variable SA_PASSWORD no está definida}"

echo "[entrypoint] Iniciando SQL Server en segundo plano..."
/opt/mssql/bin/sqlservr &
SQL_PID=$!

# ─────────────────────────────────────────────────────────────────────────────
# Esperar a que SQL Server esté disponible
# ─────────────────────────────────────────────────────────────────────────────
echo "[entrypoint] Esperando que SQL Server esté listo..."
attempt=0
until "${SQLCMD}" -S localhost -U sa -P "${SA_PASSWORD}" -Q "SELECT 1" -No >/dev/null 2>&1; do
    attempt=$((attempt + 1))
    if [ "${attempt}" -ge "${MAX_RETRIES}" ]; then
        echo "[entrypoint] ERROR: SQL Server no respondió tras ${MAX_RETRIES} intentos. Abortando."
        kill "${SQL_PID}"
        exit 1
    fi
    echo "[entrypoint] Intento ${attempt}/${MAX_RETRIES}: no disponible aún, reintentando en ${RETRY_INTERVAL}s..."
    sleep "${RETRY_INTERVAL}"
done

echo "[entrypoint] SQL Server listo."

# ─────────────────────────────────────────────────────────────────────────────
# Ejecutar el script de inicialización (solo si existe)
# ─────────────────────────────────────────────────────────────────────────────
if [ -f "${INIT_SCRIPT}" ]; then
    echo "[entrypoint] Ejecutando ${INIT_SCRIPT}..."
    "${SQLCMD}" -S localhost -U sa -P "${SA_PASSWORD}" -i "${INIT_SCRIPT}" -No
    echo "[entrypoint] Init script completado."
else
    echo "[entrypoint] No se encontró init script en ${INIT_SCRIPT}. Omitiendo."
fi

# ─────────────────────────────────────────────────────────────────────────────
# Pasar a foreground para que Docker monitoree el proceso
# ─────────────────────────────────────────────────────────────────────────────
echo "[entrypoint] SQL Server corriendo (PID ${SQL_PID})."
wait "${SQL_PID}"
