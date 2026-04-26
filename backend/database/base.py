"""
Base declarativa compartida por todos los modelos de tenant.

Todos los modelos de negocio deben importar `Base` desde aquí.
"""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass
