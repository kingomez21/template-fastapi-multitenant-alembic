"""
Repositorio de acceso a datos para la tabla `tenants` del master MySQL.

Todas las consultas al master deben pasar por aquí para mantener
el código de negocio desacoplado de SQLAlchemy.
"""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database.master.models import TenantRecord


async def get_tenant_by_slug(
    session: AsyncSession, slug: str
) -> TenantRecord | None:
    """
    Devuelve el TenantRecord activo con el slug dado, o None si no existe.

    Args:
        session: Sesión async del master MySQL.
        slug:    Identificador único del tenant (p.ej. 'acme').
    """
    result = await session.execute(
        select(TenantRecord).where(
            TenantRecord.slug == slug,
            TenantRecord.is_active.is_(True),
        )
    )
    return result.scalar_one_or_none()


async def list_active_tenants(session: AsyncSession) -> list[TenantRecord]:
    """
    Devuelve todos los TenantRecord activos ordenados por id.

    Útil para tareas de administración o inicialización en el lifespan.
    """
    result = await session.execute(
        select(TenantRecord)
        .where(TenantRecord.is_active.is_(True))
        .order_by(TenantRecord.id)
    )
    return list(result.scalars().all())


async def create_tenant(
    session: AsyncSession, record: TenantRecord
) -> TenantRecord:
    """
    Persiste un nuevo TenantRecord en el master y lo devuelve refrescado.

    Ejemplo:
        from database.master.models import TenantRecord, TenantStrategy
        new_tenant = TenantRecord(
            slug="globex",
            name="Globex Corp",
            strategy=TenantStrategy.SCHEMA,
            schema_name="tenant_globex",
        )
        saved = await create_tenant(session, new_tenant)
    """
    session.add(record)
    await session.commit()
    await session.refresh(record)
    return record
