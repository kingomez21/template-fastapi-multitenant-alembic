"""
Motor y sesión async por tenant.

Uso en un endpoint FastAPI:

    from backend.database.session import get_db
    from backend.database.tenant_registry import get_tenant

    @app.get("/users")
    async def list_users(
        tenant_slug: str,
        db: AsyncSession = Depends(get_db),
    ):
        ...

O bien con el slug extraído del header/JWT:

    async def get_db_for_request(request: Request) -> AsyncGenerator[AsyncSession, None]:
        slug = request.headers["X-Tenant"]
        async for session in get_db(slug):
            yield session
"""

from collections.abc import AsyncGenerator
from functools import lru_cache

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from database.register import TENANTS, Tenant, get_tenant


# ---------------------------------------------------------------------------
# Engine cache — un engine por tenant, reutilizado entre requests
# ---------------------------------------------------------------------------

@lru_cache(maxsize=None)
def _get_engine(async_url: str) -> AsyncEngine:
    return create_async_engine(async_url, pool_pre_ping=True, echo=False)


@lru_cache(maxsize=None)
def _get_session_factory(async_url: str) -> async_sessionmaker[AsyncSession]:
    engine = _get_engine(async_url)
    return async_sessionmaker(engine, expire_on_commit=False)


# ---------------------------------------------------------------------------
# Public helpers
# ---------------------------------------------------------------------------

def get_engine(slug: str) -> AsyncEngine:
    tenant: Tenant = get_tenant(slug)
    return _get_engine(tenant.async_url)


async def get_db(slug: str) -> AsyncGenerator[AsyncSession, None]:
    """Dependencia FastAPI que provee una sesión async para el tenant dado."""
    tenant: Tenant = get_tenant(slug)
    factory = _get_session_factory(tenant.async_url)
    async with factory() as session:
        yield session


async def dispose_all_engines() -> None:
    """Cierra todos los connection pools. Llama desde el shutdown de FastAPI."""
    for tenant in TENANTS:
        engine = _get_engine.cache_info  # no-op si no está en caché
        try:
            eng = _get_engine(tenant.async_url)
            await eng.dispose()
        except Exception:
            pass
