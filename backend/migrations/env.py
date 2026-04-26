"""
Alembic env.py — multitenancy con bases de datos aisladas.

Comportamiento según el comando:
  - `alembic revision --autogenerate`  → conecta solo al PRIMER tenant para
    inspeccionar el esquema actual (todos comparten el mismo esquema).
  - `alembic upgrade head` / programático desde FastAPI → aplica las
    migraciones a TODOS los tenants en secuencia.
"""

import sys
from logging.config import fileConfig
from pathlib import Path

from sqlalchemy import engine_from_config, pool
from alembic import context

# Asegura que `backend/` esté en el path para importar módulos propios.
sys.path.insert(0, str(Path(__file__).parent.parent))

# Importa la metadata con todos los modelos y el registry de tenants.
from database.base import Base  # noqa: E402
import database.models  # noqa: E402, F401  – registra los modelos en Base
from database.register import TENANTS  # noqa: E402

# Config de Alembic (lee alembic.ini)
config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


# ---------------------------------------------------------------------------
# Detecta si estamos en un comando `revision` (autogenerate)
# ---------------------------------------------------------------------------

def _is_revision_command() -> bool:
    """Devuelve True cuando Alembic corre el comando `revision`."""
    cmd_opts = getattr(config, "cmd_opts", None)
    if cmd_opts is None:
        return False
    cmd = getattr(cmd_opts, "cmd", None)
    if cmd is None:
        return False
    name = getattr(cmd, "__name__", "") or ""
    return name == "revision"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _run_migrations_for_url(sync_url: str) -> None:
    """Aplica migraciones pendientes a una sola base de datos."""
    config.set_main_option("sqlalchemy.url", sync_url)

    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
        )
        with context.begin_transaction():
            context.run_migrations()


# ---------------------------------------------------------------------------
# Offline mode (genera SQL, no conecta)
# ---------------------------------------------------------------------------

def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


# ---------------------------------------------------------------------------
# Online mode (conecta y ejecuta)
# ---------------------------------------------------------------------------

def run_migrations_online() -> None:
    if _is_revision_command():
        # Para autogenerate solo necesitamos un tenant representativo
        # (todos comparten el mismo esquema de tablas).
        representative = TENANTS[0]
        print(
            f"[alembic] Autogenerate: inspecting schema via tenant "
            f"'{representative.slug}'"
        )
        _run_migrations_for_url(representative.sync_url)
    else:
        # upgrade / downgrade: aplica a todos los tenants
        for tenant in TENANTS:
            print(
                f"[alembic] Migrating tenant '{tenant.slug}' → {tenant.sync_url}"
            )
            try:
                _run_migrations_for_url(tenant.sync_url)
            except Exception as exc:
                print(
                    f"[alembic] ERROR: Migration failed for tenant "
                    f"'{tenant.slug}': {exc}"
                )


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
