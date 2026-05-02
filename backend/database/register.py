"""
Registry de tenants — fuente de verdad en tiempo de ejecución.

Flujo:
  1. Al arrancar la app, `load_tenants()` hace una consulta SÍNCRONA a MySQL
     (usando PyMySQL) y llena `_tenants_cache`.
  2. Durante las peticiones, `get_tenant(slug)` busca en el caché (O(n) sobre
     decenas/centenas de tenants — suficientemente rápido).
  3. Si el slug no está en caché (tenant recién creado), el caller puede invocar
     `reload_tenants()` o `cache_tenant()` para actualizar sin reiniciar.

PyMySQL se usa aquí (y no aiomysql) porque:
  - Alembic env.py es 100% síncrono y necesita iterar sobre TENANTS.
  - La carga de tenants ocurre una sola vez en el startup; el costo es mínimo.
  - Las peticiones en vuelo usan el master MySQL async (database/master/engine.py).
"""

from __future__ import annotations

import enum
from dataclasses import dataclass, field

import pymysql
import pymysql.cursors
from sqlalchemy.engine import make_url

from config import MASTER_DB_URL_SYNC, SHARED_DB_URL_ASYNC, SHARED_DB_URL_SYNC


# ---------------------------------------------------------------------------
# Estrategias de tenant
# ---------------------------------------------------------------------------

class TenantStrategy(str, enum.Enum):
    SCHEMA = "schema"
    ISOLATED_DB = "isolated_db"


# ---------------------------------------------------------------------------
# Dataclass Tenant — DTO ligero para uso en toda la aplicación
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Tenant:
    """
    Representación en memoria de un tenant activo.

    Campos de estrategia:
      SCHEMA      → schema_name (nombre del esquema en shared_db PostgreSQL).
      ISOLATED_DB → db_async_url y db_sync_url (URLs completas de conexión;
                    soportan cualquier motor: PostgreSQL, SQL Server, etc.).
    """

    slug: str
    name: str
    strategy: TenantStrategy

    # Estrategia SCHEMA
    schema_name: str | None = field(default=None)

    # Estrategia ISOLATED_DB — URLs completas almacenadas en el master MySQL
    db_async_url: str | None = field(default=None)
    db_sync_url: str | None = field(default=None)

    # ------------------------------------------------------------------
    # URLs resueltas (propiedades de solo lectura)
    # ------------------------------------------------------------------

    @property
    def async_url(self) -> str:
        """URL async para SQLAlchemy. Soporta cualquier dialecto/driver."""
        if self.strategy == TenantStrategy.SCHEMA:
            return SHARED_DB_URL_ASYNC
        if not self.db_async_url:
            raise ValueError(
                f"Tenant {self.slug!r} tiene strategy=isolated_db "
                "pero db_async_url no está configurado en el master DB."
            )
        return self.db_async_url

    @property
    def sync_url(self) -> str:
        """URL síncrona para Alembic. Soporta cualquier dialecto/driver."""
        if self.strategy == TenantStrategy.SCHEMA:
            return SHARED_DB_URL_SYNC
        if not self.db_sync_url:
            raise ValueError(
                f"Tenant {self.slug!r} tiene strategy=isolated_db "
                "pero db_sync_url no está configurado en el master DB."
            )
        return self.db_sync_url


# ---------------------------------------------------------------------------
# Carga desde el master MySQL (síncrona — uso en startup / Alembic)
# ---------------------------------------------------------------------------

def load_tenants() -> list[Tenant]:
    """
    Lee todos los tenants activos de la tabla `tenants` en el master MySQL.

    Usa PyMySQL directamente para ser compatible con contextos síncronos
    (Alembic, scripts de administración, etc.).
    """
    db_url = make_url(MASTER_DB_URL_SYNC)
    conn = pymysql.connect(
        host=db_url.host or "localhost",
        port=db_url.port or 3306,
        user=db_url.username,
        password=db_url.password or "",
        database=db_url.database,
        cursorclass=pymysql.cursors.DictCursor,
        charset="utf8mb4",
    )
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT slug, name, strategy, schema_name, "
                "db_async_url, db_sync_url "
                "FROM tenants WHERE is_active = 1 ORDER BY id"
            )
            rows = cur.fetchall()
    finally:
        conn.close()

    return [
        Tenant(
            slug=row["slug"],
            name=row["name"],
            strategy=TenantStrategy(row["strategy"]),
            schema_name=row.get("schema_name"),
            db_async_url=row.get("db_async_url"),
            db_sync_url=row.get("db_sync_url"),
        )
        for row in rows
    ]


# ---------------------------------------------------------------------------
# Caché en módulo
# ---------------------------------------------------------------------------

_tenants_cache: list[Tenant] | None = None


def get_tenants() -> list[Tenant]:
    """Devuelve la lista cacheada de tenants, cargándola si es necesario."""
    global _tenants_cache
    if _tenants_cache is None:
        _tenants_cache = load_tenants()
    return _tenants_cache


def reload_tenants() -> list[Tenant]:
    """Fuerza una recarga desde el master MySQL y actualiza el caché."""
    global _tenants_cache
    _tenants_cache = load_tenants()
    return _tenants_cache


def cache_tenant(tenant: Tenant) -> None:
    """
    Agrega o reemplaza un tenant en el caché sin recargar todos.

    Útil cuando se detecta un slug nuevo en la dependencia async y se quiere
    evitar futuras recargas completas para ese tenant.
    """
    global _tenants_cache
    tenants = get_tenants()
    updated = [t for t in tenants if t.slug != tenant.slug]
    updated.append(tenant)
    _tenants_cache = updated


def get_tenant(slug: str) -> Tenant:
    """
    Busca un tenant en el caché por su slug.

    Raises:
        KeyError: si el tenant no existe en el caché actual.
    """
    for t in get_tenants():
        if t.slug == slug:
            return t
    raise KeyError(f"Tenant not found: {slug!r}")


# ---------------------------------------------------------------------------
# Lista lazy — compatibilidad con código que itera TENANTS (p.ej. Alembic env.py)
# ---------------------------------------------------------------------------

class _LazyTenantList:
    def __iter__(self):
        return iter(get_tenants())

    def __len__(self):
        return len(get_tenants())

    def __getitem__(self, idx):
        return get_tenants()[idx]


TENANTS = _LazyTenantList()
