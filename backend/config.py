import json
import os
from functools import lru_cache
from pathlib import Path
from dotenv import load_dotenv

from fastapi.templating import Jinja2Templates

load_dotenv()  # Carga variables de entorno desde .env

BASE_DIR = Path(__file__).parent.parent

# ---------------------------------------------------------------------------
# Config general
# ---------------------------------------------------------------------------
DEV_MODE: bool = os.getenv("DEV_MODE", "0") == "1"
MASTER_DB_URL_ASYNC: str = os.getenv("MASTER_DB_URL_ASYNC", "postgresql+asyncpg://postgres:postgres@localhost:5000/appname")
MASTER_DB_URL_SYNC: str = os.getenv("MASTER_DB_URL_SYNC", "postgresql+psycopg2://postgres:postgres@localhost:5000/appname")
TENANT: str = os.getenv("DEV_TENANT", "acme")  # Solo se usa en DEV_MODE para forzar un tenant fijo
APP_DOMAIN: str = os.getenv("APP_DOMAIN", "localhost")  # Dominio base

# ---------------------------------------------------------------------------
# Vite manifest helpers
# ---------------------------------------------------------------------------

def _read_manifest() -> dict:
    path = BASE_DIR / "static" / "dist" / ".vite" / "manifest.json"
    return json.loads(path.read_text())


@lru_cache(maxsize=1)
def _read_manifest_cached() -> dict:
    return _read_manifest()


def vite_asset(src: str) -> str:
    """Resolve a Vite source key to its built asset URL.

    In DEV mode the manifest is re-read on every call so live builds are
    reflected immediately.  In PROD the manifest is cached after the first
    read.
    """
    manifest = _read_manifest() if DEV_MODE else _read_manifest_cached()
    entry = manifest.get(src)
    if entry is None:
        raise KeyError(f"Vite asset not found in manifest: {src!r}")
    return f"/static/dist/{entry['file']}"


# ---------------------------------------------------------------------------
# Templates
# ---------------------------------------------------------------------------

templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))
templates.env.globals["vite_asset"] = vite_asset
templates.env.globals["DEV_MODE"] = DEV_MODE