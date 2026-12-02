"""Async SQLAlchemy engine and session management with PostgreSQL + pgvector probing."""

from __future__ import annotations

import logging
from collections.abc import AsyncGenerator

from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.config import get_settings
from app.db.models import Base

log = logging.getLogger("camelcase.db")


class DatabaseManager:
    """Manages the async SQLAlchemy engine, schema initialization, and dialect metadata."""

    def __init__(self) -> None:
        self.engine: AsyncEngine | None = None
        self.session_factory: async_sessionmaker[AsyncSession] | None = None
        self.active_dialect: str = "uninitialized"
        self.active_url_masked: str = ""
        self.pgvector_enabled: bool = False

    async def initialize(self, explicit_url: str | None = None) -> None:
        """Connect to PostgreSQL (+pgvector) when configured or reachable, else SQLite fallback."""
        settings = get_settings()
        configured = explicit_url or settings.normalized_database_url()

        if configured:
            await self._connect_and_prepare(configured)
            return

        # Probe local Podman/Docker PostgreSQL if running on 127.0.0.1:5432
        try:
            probe_engine = create_async_engine(
                settings.postgres_probe_url,
                pool_pre_ping=True,
                connect_args={"timeout": 1.2},
            )
            async with probe_engine.connect() as conn:
                await conn.execute(text("SELECT 1"))
            await probe_engine.dispose()
            await self._connect_and_prepare(settings.postgres_probe_url)
            return
        except Exception:
            fallback_url = f"sqlite+aiosqlite:///{settings.sqlite_fallback_path}"
            log.info("Local PostgreSQL daemon not detected; activating SQLite async adapter.")
            await self._connect_and_prepare(fallback_url)

    async def _connect_and_prepare(self, url: str) -> None:
        if self.engine is not None:
            await self.engine.dispose()

        is_postgres = url.startswith("postgresql")
        engine_kwargs: dict = {"future": True}
        if is_postgres:
            engine_kwargs["pool_size"] = 10
            engine_kwargs["max_overflow"] = 20
            engine_kwargs["pool_pre_ping"] = True

        self.engine = create_async_engine(url, **engine_kwargs)
        self.session_factory = async_sessionmaker(
            self.engine, class_=AsyncSession, expire_on_commit=False
        )
        self.active_dialect = "postgresql" if is_postgres else "sqlite"
        self.active_url_masked = url.split("@")[-1] if "@" in url else url

        async with self.engine.begin() as conn:
            if is_postgres:
                await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
                self.pgvector_enabled = True
            else:
                await conn.execute(text("PRAGMA journal_mode=WAL"))
                await conn.execute(text("PRAGMA foreign_keys=ON"))
                self.pgvector_enabled = False

            await conn.run_sync(Base.metadata.create_all)
            await self._ensure_oauth_columns(conn, is_postgres)

            if is_postgres:
                await conn.execute(
                    text(
                        "CREATE INDEX IF NOT EXISTS ix_knowledge_chunks_embedding_hnsw "
                        "ON knowledge_chunks USING hnsw (embedding vector_cosine_ops)"
                    )
                )

        log.info(
            "Database ready | dialect=%s pgvector=%s target=%s",
            self.active_dialect,
            self.pgvector_enabled,
            self.active_url_masked,
        )

    async def _ensure_oauth_columns(self, conn, is_postgres: bool) -> None:
        """Idempotently add OAuth columns on pre-existing databases created before v0002."""
        new_cols = [
            ("oauth_provider", "VARCHAR(32)"),
            ("oauth_sub", "VARCHAR(128)"),
            ("avatar_url", "VARCHAR(512)"),
        ]
        if is_postgres:
            for col_name, col_type in new_cols:
                await conn.execute(
                    text(f"ALTER TABLE users ADD COLUMN IF NOT EXISTS {col_name} {col_type}")
                )
            await conn.execute(
                text("ALTER TABLE users ALTER COLUMN password_hash DROP NOT NULL")
            )
        else:
            existing = {
                row[1] for row in (await conn.execute(text("PRAGMA table_info(users)"))).all()
            }
            for col_name, col_type in new_cols:
                if col_name not in existing:
                    await conn.execute(
                        text(f"ALTER TABLE users ADD COLUMN {col_name} {col_type}")
                    )

    async def close(self) -> None:
        """Dispose connection pool cleanly."""
        if self.engine is not None:
            await self.engine.dispose()
            self.engine = None
            self.session_factory = None

    async def session(self) -> AsyncGenerator[AsyncSession, None]:
        """Yield a scoped async database session."""
        if self.session_factory is None:
            await self.initialize()
        assert self.session_factory is not None
        async with self.session_factory() as db_session:
            yield db_session


db_manager = DatabaseManager()


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency returning an AsyncSession."""
    async for session in db_manager.session():
        yield session
