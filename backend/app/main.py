"""FastAPI application entrypoint for camelCase."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api import (
    routes_auth,
    routes_chat,
    routes_eval,
    routes_learn,
    routes_mastery,
    routes_problems,
    routes_rag,
    routes_sandbox,
)
from app.config import get_settings
from app.db.session import db_manager
from app.rag.hybrid_retriever import hybrid_retriever
from app.sandbox.problem_bank import PROBLEMS

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(name)s | %(levelname)s | %(message)s",
    datefmt="%H:%M:%S",
)


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Initialize PostgreSQL/pgvector (or SQLite fallback) and index the 24-guide corpus."""
    await db_manager.initialize()
    assert db_manager.session_factory is not None
    async with db_manager.session_factory() as db:
        await hybrid_retriever.bootstrap(db)
    yield
    await db_manager.close()


app = FastAPI(
    title="camelCase API",
    version="1.0.0",
    description="Technical interview studio, isolated Python sandbox, and hybrid pgvector + BM25 engine.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(routes_auth.router)
app.include_router(routes_learn.router)
app.include_router(routes_problems.router)
app.include_router(routes_sandbox.router)
app.include_router(routes_mastery.router)
app.include_router(routes_rag.router)
app.include_router(routes_chat.router)
app.include_router(routes_eval.router)


@app.get("/api/health")
async def health_status() -> dict:
    """Return active database dialect, pgvector state, corpus size, and default LLM provider."""
    settings = get_settings()
    provider, model_name = settings.detect_active_provider()
    return {
        "status": "ok",
        "service": "camelCase",
        "database_dialect": db_manager.active_dialect,
        "pgvector_enabled": db_manager.pgvector_enabled,
        "indexed_chunks": len(hybrid_retriever._chunks_by_id),
        "problem_count": len(PROBLEMS),
        "default_provider": provider,
        "default_model": model_name,
    }


# Serve compiled React SPA in single-container production deployments
_FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if _FRONTEND_DIST.is_dir():
    assets_dir = _FRONTEND_DIST / "assets"
    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    async def serve_spa(full_path: str):
        candidate = _FRONTEND_DIST / full_path
        if full_path and candidate.is_file():
            return FileResponse(str(candidate))
        return FileResponse(str(_FRONTEND_DIST / "index.html"))
