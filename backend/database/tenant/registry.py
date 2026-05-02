"""
Connection Registry — caché de AsyncEngines indexado por tenant.

Patrón utilizado:
  ┌─────────────────────────────────────────────────────────────────────────┐
  │  "schema:<schema_name>"  →  Engine compartido (shared PG)              │
  │  "isolated:<slug>"       →  Engine dedicado (credenciales del tenant)  │
  └─────────────────────────────────────────────────────────────────────────┘

Un engine se crea la primera vez que se necesita y se reutiliza para todas
las peticiones posteriores del mismo tenant (Connection Pooling).

El registro es process-local. En entornos multi-worker (Gunicorn) cada worker
mantiene su propio registro; esto es correcto porque cada worker tiene su
propio event loop.
"""

from __future__ import annotations

import asyncio
import logging

from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from config import SHARED_DB_URL_ASYNC, SHARED_DB_POOL_SIZE, SHARED_DB_MAX_OVERFLOW
from database.register import Tenant, TenantStrategy

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Estado interno
# ---------------------------------------------------------------------------

_registry: dict[str, AsyncEngine] = {}
_registry_lock = asyncio.Lock()

_shared_engine: AsyncEngine | None = None
_shared_engine_lock = asyncio.Lock()


# ---------------------------------------------------------------------------
# Engine para tenants de estrategia SCHEMA (PostgreSQL compartida)
# ---------------------------------------------------------------------------

async def _get_shared_engine() -> AsyncEngine:
    """
    Devuelve (creando si es necesario) el engine PostgreSQL compartido.

    Este engine es el mismo para todos los tenants de tipo SCHEMA.
    El aislamiento real se logra mediante search_path (ver tenant/engine.py).
    """
    global _shared_engine
    if _shared_engine is not None:
        return _shared_engine
    async with _shared_engine_lock:
        if _shared_engine is None:
            logger.info("Creating shared PostgreSQL engine")
            _shared_engine = create_async_engine(
                SHARED_DB_URL_ASYNC,
                pool_size=SHARED_DB_POOL_SIZE,
                max_overflow=SHARED_DB_MAX_OVERFLOW,
                pool_pre_ping=True,
                echo=False,
            )
    return _shared_engine


# ---------------------------------------------------------------------------
# Engine para tenants de estrategia ISOLATED_DB
# ---------------------------------------------------------------------------

async def _get_isolated_engine(tenant: Tenant) -> AsyncEngine:
    """
    Devuelve (creando si es necesario) el engine dedicado del tenant.

    Usa double-checked locking para evitar crear engines duplicados en
    entornos concurrentes.
    """
    cache_key = f"isolated:{tenant.slug}"
    if cache_key in _registry:
        return _registry[cache_key]

    async with _registry_lock:
        if cache_key not in _registry:
            logger.info("Creating isolated engine for tenant %r", tenant.slug)
            _registry[cache_key] = create_async_engine(
                    tenant.async_url,  # URL completa almacenada en el master MySQL
            )
    return _registry[cache_key]


# ---------------------------------------------------------------------------
# API pública
# ---------------------------------------------------------------------------

async def get_engine_for_tenant(tenant: Tenant) -> AsyncEngine:
    """
    Punto de entrada principal del registro.

    Devuelve el AsyncEngine correcto según la estrategia del tenant:
      - SCHEMA      → engine PostgreSQL compartido (mismo para todos los SCHEMA)
      - ISOLATED_DB → engine dedicado para ese tenant (cacheado por slug)
    """
    if tenant.strategy == TenantStrategy.SCHEMA:
        cache_key = f"schema:{tenant.schema_name}"
        if cache_key not in _registry:
            async with _registry_lock:
                if cache_key not in _registry:
                    _registry[cache_key] = await _get_shared_engine()
        return _registry[cache_key]
    else:
        return await _get_isolated_engine(tenant)


async def dispose_all_tenant_engines() -> None:
    """
    Cierra todos los connection pools del registro.

    Debe llamarse en el evento shutdown de FastAPI para liberar
    conexiones de forma ordenada.
    """
    global _shared_engine
    for cache_key, engine in list(_registry.items()):
        try:
            await engine.dispose()
            logger.debug("Disposed engine %r", cache_key)
        except Exception:
            logger.exception("Error disposing engine %r", cache_key)
    _registry.clear()

    if _shared_engine is not None:
        try:
            await _shared_engine.dispose()
        except Exception:
            logger.exception("Error disposing shared PG engine")
        _shared_engine = None
