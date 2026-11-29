"""Hermetic async database fixtures for the camelCase test suite."""

from __future__ import annotations

from collections.abc import AsyncGenerator
from pathlib import Path

import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import db_manager
from app.rag.hybrid_retriever import hybrid_retriever


@pytest_asyncio.fixture()
async def db_session(tmp_path: Path) -> AsyncGenerator[AsyncSession, None]:
    """Provide a clean temporary async database initialized with the 24-guide corpus."""
    test_db_file = tmp_path / "test_camelcase.db"
    await db_manager.initialize(explicit_url=f"sqlite+aiosqlite:///{test_db_file}")
    assert db_manager.session_factory is not None
    async with db_manager.session_factory() as session:
        await hybrid_retriever.bootstrap(session, force_reindex=True)
        yield session
    await db_manager.close()
