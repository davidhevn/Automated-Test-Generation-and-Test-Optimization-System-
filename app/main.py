"""FastAPI application factory for AutoTestOpt."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import APIRouter, FastAPI
from fastapi.staticfiles import StaticFiles

from app.api import (
    routes_execution,
    routes_generation,
    routes_review,
    routes_spec,
    routes_ws,
)
from app.config import get_settings
from app.db import init_db

WEB_DIR = Path(__file__).parent / "web"


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    init_db()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="AutoTestOpt",
        description="Automated Test Generation and Test Optimization System (Group 5 / Topic 5)",
        version=settings.app_version,
        lifespan=lifespan,
    )

    api = APIRouter(prefix="/api")

    @api.get("/health", tags=["system"], summary="Liveness probe")
    @api.head("/health", include_in_schema=False)
    def health() -> dict[str, str]:
        return {"status": "ok", "version": settings.app_version}

    for module in (routes_spec, routes_generation, routes_review, routes_execution, routes_ws):
        api.include_router(module.router)
    app.include_router(api)

    # Static Web Workbench (Phase 7B) - mounted last so /api and /docs take precedence.
    app.mount("/", StaticFiles(directory=WEB_DIR, html=True), name="web")
    return app


app = create_app()
