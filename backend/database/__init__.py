"""
database/ — Capa de acceso a datos.

Estructura:
  database/master/  → MySQL: configuración global, tabla tenants.
  database/tenant/  → PostgreSQL: datos de negocio de cada cliente.
  database/register.py → Registry en memoria de tenants activos (Tenant DTO).
  database/migrate.py  → Runner de migraciones Alembic por tenant.

Importaciones recomendadas:

    # Master (MySQL)
    from database.master import MasterBase, TenantRecord, TenantStrategy
    from database.master import get_master_db, dispose_master_engine

    # Tenant (PostgreSQL)
    from database.tenant import TenantBase, get_tenant_db
    from database.tenant import dispose_all_tenant_engines

    # Registry compartido
    from database.register import Tenant, TenantStrategy, get_tenant, TENANTS
"""
