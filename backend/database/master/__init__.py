"""
database/master — Base de datos maestra (MySQL).

Expone los símbolos principales para importación conveniente:

    from database.master import MasterBase, TenantRecord, TenantStrategy
    from database.master import get_master_db, get_master_engine
"""

from database.master.base import MasterBase
from database.master.engine import dispose_master_engine, get_master_db, get_master_engine
from database.master.models import TenantRecord, TenantStrategy

__all__ = [
    "MasterBase",
    "TenantRecord",
    "TenantStrategy",
    "get_master_engine",
    "get_master_db",
    "dispose_master_engine",
]
