import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, Response
from fastapi.staticfiles import StaticFiles

from config import BASE_DIR, DEV_MODE
from database.master.engine import dispose_master_engine
from database.migrate import run_migrations_for_all_tenants
from database.tenant.registry import dispose_all_tenant_engines
from routers.web.test import test_app

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Lifespan — startup / shutdown
# ---------------------------------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("Running tenant migrations on startup...")
    run_migrations_for_all_tenants()
    logger.info("Tenant migrations complete.")
    yield
    # Shutdown: cierra pools de tenants y del master MySQL
    await dispose_all_tenant_engines()
    await dispose_master_engine()


# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------

app = FastAPI(
    title="Template FastAPI Multitenant Alembic",
    description="A template for a FastAPI application with multitenancy and Alembic migrations",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")


@app.get("/sw.js", include_in_schema=False)
async def service_worker():
    if DEV_MODE:
        return Response(status_code=404)
    return FileResponse(
        str(BASE_DIR / "static" / "dist" / "sw.js"),
        media_type="application/javascript",
        headers={"Service-Worker-Allowed": "/"},
    )


@app.get("/workbox-{suffix}.js", include_in_schema=False)
async def workbox_runtime(suffix: str):
    if DEV_MODE:
        return Response(status_code=404)
    return FileResponse(
        str(BASE_DIR / "static" / "dist" / f"workbox-{suffix}.js"),
        media_type="application/javascript",
    )


@app.get("/manifest.webmanifest", include_in_schema=False)
async def web_manifest():
    if DEV_MODE:
        return Response(status_code=404)
    return FileResponse(
        str(BASE_DIR / "static" / "dist" / "manifest.webmanifest"),
        media_type="application/manifest+json",
    )

@app.get("/health")
async def health():
    return {"status": "ok"}

# ---------------------------------------------------------------------------
# Include sub-routers
# ---------------------------------------------------------------------------
app.include_router(test_app)

from routers.api.users import router as users_router  # noqa: E402
app.include_router(users_router)
