from fastapi import Request
from fastapi.responses import HTMLResponse
from fastapi.routing import APIRouter

from config import templates

test_app = APIRouter(prefix="/test", tags=["test"])


@test_app.get("/perfil", response_class=HTMLResponse)
async def test_perfil(request: Request):
    return templates.TemplateResponse(request, "perfil.html")


@test_app.get("/about", response_class=HTMLResponse)
async def test_about(request: Request):
    return templates.TemplateResponse(request, "about.html")
