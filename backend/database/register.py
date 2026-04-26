from dataclasses import dataclass

import psycopg2
import psycopg2.extras

from config import MASTER_DB_URL_SYNC

@dataclass(frozen=True)
class Tenant:
    slug: str
    name: str
    async_url: str
    sync_url: str

# ---------------------------------------------------------------------------
# Carga desde la master DB
# ---------------------------------------------------------------------------

def _to_psycopg2_dsn(url: str) -> str:
    """Convierte una URL SQLAlchemy a una URL compatible con psycopg2.
    Ej: 'postgresql+psycopg2://...' → 'postgresql://...'
    """
    return url.replace("postgresql+psycopg2://", "postgresql://", 1)


def load_tenants() -> list[Tenant]:
    """Lee todos los tenants activos de la master DB."""
    conn = psycopg2.connect(_to_psycopg2_dsn(MASTER_DB_URL_SYNC))
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(
                "SELECT slug, name, async_url, sync_url "
                "FROM tenant WHERE is_active = TRUE ORDER BY id"
            )
            rows = cur.fetchall()
    finally:
        conn.close()

    return [
        Tenant(
            slug=row["slug"],
            name=row["name"],
            async_url=row["async_url"],
            sync_url=row["sync_url"],
        )
        for row in rows
    ]


# Caché en módulo — se carga la primera vez que se importa el registry.
# Llama a reload_tenants() si necesitas refrescar en caliente.
_tenants_cache: list[Tenant] | None = None


def get_tenants() -> list[Tenant]:
    """Devuelve la lista cacheada de tenants, cargándola si es necesario."""
    global _tenants_cache
    if _tenants_cache is None:
        _tenants_cache = load_tenants()
    return _tenants_cache


def reload_tenants() -> list[Tenant]:
    """Fuerza una recarga desde la master DB y actualiza el caché."""
    global _tenants_cache
    _tenants_cache = load_tenants()
    return _tenants_cache


def get_tenant(slug: str) -> Tenant:
    for t in get_tenants():
        if t.slug == slug:
            return t
    raise KeyError(f"Tenant not found: {slug!r}")


# Alias para compatibilidad con el código existente que itera sobre TENANTS.
# Evalúa de forma diferida para no conectar a la BD en tiempo de import.
class _LazyTenantList:
    def __iter__(self):
        return iter(get_tenants())

    def __len__(self):
        return len(get_tenants())

    def __getitem__(self, idx):
        return get_tenants()[idx]


TENANTS = _LazyTenantList()
