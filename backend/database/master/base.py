"""
Base declarativa exclusiva para los modelos de la base de datos maestra (MySQL).

Todos los modelos de administración/configuración deben importar `MasterBase`
desde aquí. Nunca mezclar con `TenantBase` para evitar conflictos de metadata.
"""

from sqlalchemy.orm import DeclarativeBase


class MasterBase(DeclarativeBase):
    pass
