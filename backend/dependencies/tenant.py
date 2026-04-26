"""
Dependencia de tenant para FastAPI.

Orden de resolución del tenant slug:

  1. Subdominio de la request  →  acme.miapp.com  →  "acme"
  2. Header X-Tenant           →  X-Tenant: acme  →  "acme"
  3. (Solo DEV) Variable DEV_TENANT en .env / entorno → valor fijo para desarrollo

Si ninguna fuente provee el slug, devuelve HTTP 400.
Si el slug no existe en la master DB, devuelve HTTP 404.

Configuración DEV:
  En el archivo .env (o variable de entorno) pon:
      DEV_TENANT=acme
  Con eso todos los requests usarán ese tenant sin necesidad de header ni subdominio.
  En producción (DEV_MODE=0) esta variable se ignora completamente.
"""
from fastapi import HTTPException, Request

from config import DEV_MODE, APP_DOMAIN, TENANT
from database.register import Tenant, get_tenant

# Slug fijo para desarrollo. Solo se aplica cuando DEV_MODE=1.
_DEV_TENANT: str = TENANT

# Dominio base de la app. Se usa para extraer el subdominio.
# Ejemplo: si APP_DOMAIN=miapp.com y el host es acme.miapp.com → slug "acme"
_APP_DOMAIN: str = APP_DOMAIN


def _slug_from_subdomain(host: str) -> str | None:
    """Extrae el subdominio de un host si corresponde al APP_DOMAIN."""
    # Elimina puerto si lo trae (acme.miapp.com:8000 → acme.miapp.com)
    host = host.split(":")[0]
    if host == _APP_DOMAIN or not host.endswith(f".{_APP_DOMAIN}"):
        return None
    subdomain = host[: -(len(_APP_DOMAIN) + 1)]  # quita ".dominio.com"
    # Solo acepta subdominios simples (sin puntos internos)
    if "." in subdomain or not subdomain:
        return None
    return subdomain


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
        # En desarrollo el slug puede sobreescribirse con el header X-Tenant
        # para probar distintos tenants sin reiniciar. Si no hay header, usa
        # el valor de DEV_TENANT del entorno.
        slug = request.headers.get("X-Tenant") or _DEV_TENANT
    else:
        # Producción: subdominio tiene prioridad sobre el header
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

    try:
        return get_tenant(slug)
    except KeyError:
        raise HTTPException(
            status_code=404,
            detail=f"Tenant '{slug}' no encontrado.",
        )
