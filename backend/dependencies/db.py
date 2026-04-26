"""
Dependencia de sesión de base de datos por tenant.

Encadena get_current_tenant → get_db para que cada endpoint reciba
automáticamente una sesión async conectada a la BD del tenant activo.

Uso en un endpoint:

    from typing import Annotated
    from fastapi import Depends
    from sqlalchemy.ext.asyncio import AsyncSession
    from dependencies.db import DbDep

    @router.get("/items")
    async def list_items(db: DbDep):
        ...

O si también necesitas el objeto Tenant:

    from dependencies.tenant import get_current_tenant
    from dependencies.db import DbDep

    @router.get("/items")
    async def list_items(
        db: DbDep,
        tenant: Tenant = Depends(get_current_tenant),
    ):
        ...
"""

from collections.abc import AsyncGenerator
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from database.register import Tenant
from database.session import get_db
from dependencies.tenant import get_current_tenant


async def _get_tenant_db(
    tenant: Tenant = Depends(get_current_tenant),
) -> AsyncGenerator[AsyncSession, None]:
    async for session in get_db(tenant.slug):
        yield session


# Tipo listo para usar como anotación en cualquier endpoint o router.
DbDep = Annotated[AsyncSession, Depends(_get_tenant_db)]
