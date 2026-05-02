"""
Motor y sesión async para la base de datos maestra (MySQL).

Crea un único AsyncEngine singleton con pool de conexiones.
Uso:

    from database.master.engine import get_master_db
    from sqlalchemy.ext.asyncio import AsyncSession

    async def my_handler(session: AsyncSession = Depends(get_master_db)):
        ...
"""

from __future__ import annotations

from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from config import MASTER_DB_URL_ASYNC, MASTER_DB_POOL_SIZE, MASTER_DB_MAX_OVERFLOW, MASTER_DB_POOL_RECYCLE

# ---------------------------------------------------------------------------
# Singletons — creados una sola vez al primer uso
# ---------------------------------------------------------------------------

_engine: AsyncEngine | None = None
_session_factory: async_sessionmaker[AsyncSession] | None = None


def get_master_engine() -> AsyncEngine:
    """Devuelve (creando si es necesario) el engine MySQL del master."""
    global _engine
    if _engine is None:
        _engine = create_async_engine(
            MASTER_DB_URL_ASYNC,
            pool_size=MASTER_DB_POOL_SIZE,
            max_overflow=MASTER_DB_MAX_OVERFLOW,
            pool_pre_ping=True,
            pool_recycle=MASTER_DB_POOL_RECYCLE,
            echo=False,
        )
    return _engine


def get_master_session_factory() -> async_sessionmaker[AsyncSession]:
    global _session_factory
    if _session_factory is None:
        _session_factory = async_sessionmaker(
            get_master_engine(), expire_on_commit=False
        )
    return _session_factory


# ---------------------------------------------------------------------------
# Dependencia FastAPI
# ---------------------------------------------------------------------------

async def get_master_db() -> AsyncGenerator[AsyncSession, None]:
    """Dependencia que provee una sesión async para el master MySQL."""
    factory = get_master_session_factory()
    async with factory() as session:
        yield session


# ---------------------------------------------------------------------------
# Shutdown
# ---------------------------------------------------------------------------

async def dispose_master_engine() -> None:
    """Cierra el connection pool del master. Llama desde el shutdown de FastAPI."""
    global _engine, _session_factory
    if _engine is not None:
        await _engine.dispose()
        _engine = None
        _session_factory = None
