"""
database/tenant — Bases de datos de tenants (PostgreSQL).

Expone los símbolos principales para importación conveniente:

    from database.tenant import TenantBase, get_tenant_db
    from database.tenant import dispose_all_tenant_engines
"""

from database.tenant.base import TenantBase
from database.tenant.engine import get_tenant_db
from database.tenant.registry import dispose_all_tenant_engines

__all__ = [
    "TenantBase",
    "get_tenant_db",
    "dispose_all_tenant_engines",
]
