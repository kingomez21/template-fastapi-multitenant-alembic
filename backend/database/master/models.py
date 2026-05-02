"""
Modelos de administración para la base de datos maestra (MySQL).

La tabla `tenants` es la fuente de verdad del sistema multitenant:
guarda qué estrategia de aislamiento usa cada cliente y sus credenciales
de conexión según la estrategia elegida.

Estrategias disponibles:
  - SCHEMA      → BD PostgreSQL compartida; cada tenant tiene su propio esquema.
  - ISOLATED_DB → BD completamente dedicada al tenant (PostgreSQL, SQL Server,
                  etc.); las URLs de conexión completas se almacenan en
                  db_async_url y db_sync_url para soportar cualquier dialecto
                  SQLAlchemy.
"""

import enum
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Enum as SAEnum, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from database.master.base import MasterBase

class TenantStrategy(str, enum.Enum):
    SCHEMA = "schema"
    ISOLATED_DB = "isolated_db"

class TenantRecord(MasterBase):
    __tablename__ = "tenants"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    slug: Mapped[str] = mapped_column(
        String(100), unique=True, nullable=False, index=True,
        comment="Identificador único del tenant (p.ej. 'acme')",
    )
    name: Mapped[str] = mapped_column(
        String(255), nullable=False,
        comment="Nombre descriptivo del cliente",
    )
    strategy: Mapped[TenantStrategy] = mapped_column(
        SAEnum(TenantStrategy, name="tenantstrategy"),
        nullable=False,
        comment="Estrategia de aislamiento: 'schema' o 'isolated_db'",
    )

    # ------------------------------------------------------------------
    # Estrategia SCHEMA — PostgreSQL compartida
    # ------------------------------------------------------------------
    schema_name: Mapped[str | None] = mapped_column(
        String(100), nullable=True,
        comment="Esquema dentro de shared_db (solo para strategy='schema')",
    )

    # ------------------------------------------------------------------
    # Estrategia ISOLATED_DB — URL completa de conexión
    # Almacenar la URL completa (en lugar de campos individuales) permite
    # soportar cualquier motor SQL: PostgreSQL, SQL Server, MySQL, etc.
    # Formato async: <dialecto>+<driver>://user:pass@host:port/db?params
    # Ejemplo PG:   postgresql+asyncpg://user:pass@host:5432/db
    # Ejemplo MSSQL: mssql+aioodbc://sa:pass@host:1433/db?driver=...
    # ------------------------------------------------------------------
    db_async_url: Mapped[str | None] = mapped_column(
        Text, nullable=True,
        comment="URL async para SQLAlchemy (asyncpg, aioodbc…). Solo para strategy='isolated_db'",
    )
    db_sync_url: Mapped[str | None] = mapped_column(
        Text, nullable=True,
        comment="URL síncrona para Alembic (psycopg2, pyodbc…). Solo para strategy='isolated_db'",
    )

    # ------------------------------------------------------------------
    # Auditoría
    # ------------------------------------------------------------------
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, nullable=False,
        comment="Si es False el tenant se ignora en resolución y migraciones",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False,
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<TenantRecord slug={self.slug!r} strategy={self.strategy}>"
