"""
Connection Factory — crea la sesión PostgreSQL correcta según la estrategia.

  SCHEMA      → usa el engine compartido y establece search_path al esquema
                del tenant al inicio de cada sesión.
  ISOLATED_DB → usa el engine dedicado; no requiere search_path.

El search_path en PostgreSQL es un parámetro de sesión (no de transacción),
por lo que se aplica una vez al inicio de la sesión y se mantiene hasta que
la conexión vuelve al pool. Para garantizar que no "contamine" la siguiente
sesión que use esa conexión, lo reseteamos explícitamente al finalizar.
"""

from __future__ import annotations

from collections.abc import AsyncGenerator

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from database.register import Tenant, TenantStrategy
from database.tenant.registry import get_engine_for_tenant


async def get_tenant_db(tenant: Tenant) -> AsyncGenerator[AsyncSession, None]:
    """
    AsyncGenerator que provee una sesión correctamente configurada.

    Uso típico (ver también dependencies/db.py):

        async for session in get_tenant_db(tenant):
            result = await session.execute(select(User))

    Para estrategia SCHEMA:
        1. Obtiene el engine compartido desde el registro.
        2. Abre una sesión.
        3. Ejecuta SET search_path = "<schema>", public.
        4. Cede la sesión al caller.
        5. Al finalizar, ejecuta RESET search_path para limpiar la conexión
           antes de que regrese al pool.

    Para estrategia ISOLATED_DB:
        1. Obtiene el engine dedicado (cacheado) del registro.
        2. Abre y cede una sesión normal.
    """
    engine = await get_engine_for_tenant(tenant)
    factory = async_sessionmaker(engine, expire_on_commit=False)

    if tenant.strategy == TenantStrategy.SCHEMA:
        async with factory() as session:
            await session.execute(
                text(f'SET search_path TO "{tenant.schema_name}", public')
            )
            try:
                yield session
            finally:
                # Resetear search_path para que la conexión vuelva limpia al pool
                await session.execute(text("RESET search_path"))
    else:
        async with factory() as session:
            yield session
