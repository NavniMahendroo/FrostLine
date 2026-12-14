"""FastAPI application factory. Run with `arena serve` (or uvicorn --factory arena.app:create_app)."""

from __future__ import annotations

from fastapi import APIRouter, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from arena import __version__
from arena.config import Settings, load_settings
from arena.db import Database
from arena.engine import EngineError
from arena.routes import catalog, matches
from arena.services import Arena, ArenaBusy

DESCRIPTION = """
Frostline Arena runs bot-vs-bot territory matches on a C++ engine.
Pick two bots and a map, POST /api/matches, then load the replay in the viewer.
"""


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or load_settings()
    settings.ensure_data_dirs()
    db = Database(settings.database_url)
    db.create_all()

    app = FastAPI(title="Frostline Arena", version=__version__, description=DESCRIPTION)
    app.state.arena = Arena(settings, db)

    if settings.cors_origins:
        app.add_middleware(
            CORSMiddleware, allow_origins=settings.cors_origins, allow_methods=["*"], allow_headers=["*"]
        )

    @app.exception_handler(ArenaBusy)
    async def busy(_: Request, exc: ArenaBusy) -> JSONResponse:
        return JSONResponse({"detail": str(exc)}, status_code=429)

    @app.exception_handler(EngineError)
    async def engine_failed(_: Request, exc: EngineError) -> JSONResponse:
        return JSONResponse({"detail": str(exc)}, status_code=503)

    api = APIRouter(prefix="/api")
    api.include_router(catalog.router, tags=["catalog"])
    api.include_router(matches.router, tags=["matches"])
    app.include_router(api)

    # Static files last: "/" would otherwise shadow the API routes.
    app.mount("/assets/avatars/uploads", StaticFiles(directory=settings.upload_dir), name="uploads")
    app.mount("/assets", StaticFiles(directory=settings.assets_dir), name="assets")
    app.mount("/", StaticFiles(directory=settings.web_dir, html=True), name="web")
    return app
