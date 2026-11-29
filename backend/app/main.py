"""FastAPI application entry point."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from . import models  # noqa: F401  (ensure models are registered on Base.metadata)
from .database import Base, engine
from .routers.todos import router as todos_router

FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Create database tables before serving requests."""
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="Todo App API",
    description="A small, production-minded Todo API built with FastAPI and SQLite.",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"https?://(localhost|127\.0\.0\.1)(:\d+)?",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(todos_router)


@app.get("/api/health", tags=["meta"], summary="Health check")
def health() -> dict[str, str]:
    return {"status": "ok", "version": app.version}


# When a production bundle exists, serve it from the same origin as the API.
# The SPA is a single view, so StaticFiles(html=True) is enough.
if FRONTEND_DIST.is_dir() and (FRONTEND_DIST / "index.html").is_file():
    app.mount("/", StaticFiles(directory=FRONTEND_DIST, html=True), name="frontend")
