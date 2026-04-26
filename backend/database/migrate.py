"""
Corre las migraciones de Alembic para todos los tenants de forma programática.

Se ejecuta en el lifespan de FastAPI (startup), usando la misma configuración
que `alembic upgrade head` desde la CLI.
"""

import logging
from pathlib import Path

from alembic import command
from alembic.config import Config

logger = logging.getLogger(__name__)

# Ruta al alembic.ini (carpeta backend/)
_ALEMBIC_INI = str(Path(__file__).parent.parent / "alembic.ini")


def run_migrations_for_all_tenants() -> None:
    """Aplica `alembic upgrade head` a todos los tenants de forma síncrona.

    La iteración sobre tenants la hace env.py; aquí solo lanzamos el comando.
    """
    alembic_cfg = Config(_ALEMBIC_INI)
    try:
        command.upgrade(alembic_cfg, "head")
    except Exception as exc:
        logger.exception("Migration command failed: %s", exc)
