"""
Base declarativa para los modelos de negocio de los tenants (PostgreSQL).

Todos los modelos de tenant deben heredar de `TenantBase` para que su
metadata quede registrada en el mismo objeto y Alembic pueda introspectarlos.
"""

from sqlalchemy.orm import DeclarativeBase


class TenantBase(DeclarativeBase):
    pass
