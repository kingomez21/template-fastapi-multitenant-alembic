"""
Dependencia de tenant para FastAPI.

Orden de resolución del tenant slug:

  1. Subdominio de la request  →  acme.miapp.com  →  "acme"
  2. Header X-Tenant           →  X-Tenant: acme  →  "acme"
  3. (Solo DEV) Variable DEV_TENANT en .env / entorno → valor fijo para desarrollo

Si ninguna fuente provee el slug, devuelve HTTP 400.
Si el slug no existe, se hace un fallback async al master MySQL.
Si tampoco existe ahí, devuelve HTTP 404.

Configuración DEV:
  En el archivo .env (o variable de entorno) pon:
      DEV_TENANT=acme
  Con eso todos los requests usarán ese tenant sin necesidad de header ni subdominio.
  En producción (DEV_MODE=0) esta variable se ignora completamente.
"""

import logging

from fastapi import HTTPException, Request

from config import APP_DOMAIN, DEV_MODE, DEV_TENANT
from database.master.engine import get_master_session_factory
from database.master.repository import get_tenant_by_slug
from database.register import Tenant, TenantStrategy, cache_tenant, get_tenant

logger = logging.getLogger(__name__)

_DEV_TENANT: str = DEV_TENANT
_APP_DOMAIN: str = APP_DOMAIN


def _slug_from_subdomain(host: str) -> str | None:
    """Extrae el subdominio de un host si corresponde al APP_DOMAIN."""
    host = host.split(":")[0]
    if host == _APP_DOMAIN or not host.endswith(f".{_APP_DOMAIN}"):
        return None
    subdomain = host[: -(len(_APP_DOMAIN) + 1)]
    if "." in subdomain or not subdomain:
        return None
    return subdomain


async def _lookup_tenant_in_master(slug: str) -> Tenant | None:
    """
    Consulta el master MySQL de forma async para obtener un tenant por slug.

    Se invoca como fallback cuando el slug no está en el caché en memoria.
    Si se encuentra, el tenant se agrega al caché para futuras peticiones.
    """
    factory = get_master_session_factory()
    async with factory() as session:
        record = await get_tenant_by_slug(session, slug)

    if record is None:
        return None

    # Convertir TenantRecord → Tenant DTO y agregar al caché
    tenant = Tenant(
        slug=record.slug,
        name=record.name,
        strategy=TenantStrategy(record.strategy.value),
        schema_name=record.schema_name,
        db_async_url=record.db_async_url,
        db_sync_url=record.db_sync_url,
    )
    cache_tenant(tenant)
    logger.info("Tenant %r loaded from master DB and added to cache", slug)
    return tenant


async def get_current_tenant(request: Request) -> Tenant:
    """
    Dependencia FastAPI. Resuelve el tenant activo para la request.

    Uso en un endpoint:

        from dependencies.tenant import get_current_tenant
        from database.register import Tenant

        @router.get("/items")
        async def list_items(tenant: Tenant = Depends(get_current_tenant)):
            ...
    """
    slug: str | None = None

    if DEV_MODE and _DEV_TENANT:
        slug = request.headers.get("X-Tenant") or _DEV_TENANT
    else:
        host = request.headers.get("host", "")
        slug = _slug_from_subdomain(host) or request.headers.get("X-Tenant")

    if not slug:
        raise HTTPException(
            status_code=400,
            detail=(
                "No se pudo determinar el tenant. "
                "Usa un subdominio (acme.miapp.com) o el header X-Tenant."
            ),
        )

    # 1. Búsqueda rápida en caché
    try:
        return get_tenant(slug)
    except KeyError:
        pass

    # 2. Fallback async al master MySQL (tenant recién creado / caché vacío)
    tenant = await _lookup_tenant_in_master(slug)
    if tenant is not None:
        return tenant

    raise HTTPException(
        status_code=404,
        detail=f"Tenant {slug!r} no encontrado o inactivo.",
    )
