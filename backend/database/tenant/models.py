"""
Modelos de negocio para las bases de datos de tenant (PostgreSQL).

Todos los modelos deben heredar de TenantBase para que Alembic
pueda detectarlos durante la generación de migraciones.

Para estrategia SCHEMA: las tablas se crean dentro del esquema del tenant
(search_path lo resuelve transparentemente).
Para estrategia ISOLATED_DB: las tablas se crean en el schema público
de la base de datos dedicada del tenant.
"""

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from database.tenant.base import TenantBase


class User(TenantBase):
    """Modelo de usuario por tenant."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<User id={self.id} email={self.email!r}>"
