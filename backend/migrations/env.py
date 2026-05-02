"""
Alembic env.py — multitenancy híbrido (schema + isolated_db).

Comportamiento según el comando:

  alembic revision --autogenerate
    → Conecta al primer tenant activo para introspección.
      Todos los tenants comparten el mismo esquema de tablas.

  alembic upgrade head  (o llamada programática desde FastAPI)
    → Aplica migraciones a TODOS los tenants.
      - SCHEMA:      usa la BD PostgreSQL compartida, establece search_path al
                     esquema del tenant y guarda alembic_version en ese esquema.
      - ISOLATED_DB: conecta a la BD dedicada del tenant y corre migraciones
                     en su schema público.
"""

import sys
from logging.config import fileConfig
from pathlib import Path

from sqlalchemy import engine_from_config, pool, text
from alembic import context

sys.path.insert(0, str(Path(__file__).parent.parent))

# Importa la metadata con todos los modelos y el registry de tenants.
from database.tenant.base import TenantBase  # noqa: E402
import database.tenant.models  # noqa: E402, F401  — registra los modelos en TenantBase
from database.register import TENANTS, TenantStrategy  # noqa: E402

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = TenantBase.metadata


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _is_revision_command() -> bool:
    """Devuelve True cuando Alembic corre el comando `revision`."""
    cmd_opts = getattr(config, "cmd_opts", None)
    if cmd_opts is None:
        return False
    cmd = getattr(cmd_opts, "cmd", None)
    if cmd is None:
        return False
    return getattr(cmd, "__name__", "") == "revision"


def _run_migrations_for_tenant(tenant) -> None:
    """
    Aplica migraciones pendientes a un tenant concreto.

    Estrategia SCHEMA:
      1. Conecta a la BD PostgreSQL compartida (tenant.sync_url).
      2. Establece search_path al esquema del tenant.
      3. Usa version_table_schema para almacenar alembic_version en ese esquema.

    Estrategia ISOLATED_DB:
      1. Conecta a la BD dedicada del tenant (tenant.sync_url).
      2. Corre migraciones normales en el schema público.
    """
    # ConfigParser usa % para interpolación; escapar % → %% para evitar errores.
    config.set_main_option("sqlalchemy.url", tenant.sync_url.replace("%", "%%"))
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        if tenant.strategy == TenantStrategy.SCHEMA:
            connection.execute(
                text(f'SET search_path TO "{tenant.schema_name}", public')
            )
            connection.commit()
            context.configure(
                connection=connection,
                target_metadata=target_metadata,
                compare_type=True,
                include_schemas=True,
                version_table_schema=tenant.schema_name,
            )
        else:
            context.configure(
                connection=connection,
                target_metadata=target_metadata,
                compare_type=True,
                include_schemas=False,
                version_table_schema=None,
            )

        with context.begin_transaction():
            context.run_migrations()


# ---------------------------------------------------------------------------
# Offline mode (genera SQL sin conectar)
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
    tenants = list(TENANTS)
    if not tenants:
        print("[alembic] No tenants found in master DB — skipping migrations.")
        return

    if _is_revision_command():
        representative = tenants[0]
        print(
            f"[alembic] Autogenerate: inspecting schema via tenant "
            f"'{representative.slug}' (strategy={representative.strategy})"
        )
        _run_migrations_for_tenant(representative)
    else:
        for tenant in tenants:
            print(
                f"[alembic] Migrating tenant '{tenant.slug}' "
                f"(strategy={tenant.strategy}) → {tenant.sync_url}"
            )
            try:
                _run_migrations_for_tenant(tenant)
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
