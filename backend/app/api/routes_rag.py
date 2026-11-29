"""Hybrid retrieval inspection and custom Markdown ingestion endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.rag.hybrid_retriever import hybrid_retriever

router = APIRouter(prefix="/api/rag", tags=["rag"])


class SearchRequest(BaseModel):
    query: str = Field(..., min_length=2, max_length=500)
    top_k: int = Field(default=5, ge=1, le=10)
    dense_weight: float = Field(default=0.5, ge=0.0, le=1.0)


class IngestRequest(BaseModel):
    title: str = Field(..., min_length=2, max_length=120)
    markdown: str = Field(..., min_length=20, max_length=30_000)
    category: str = Field(default="Custom Notes", max_length=64)


@router.post("/search")
async def inspect_hybrid_search(
    payload: SearchRequest,
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Return side-by-side Dense, Okapi BM25, and Reciprocal Rank Fusion + MMR rankings."""
    return await hybrid_retriever.search(
        db=db,
        query=payload.query,
        top_k=payload.top_k,
        dense_weight=payload.dense_weight,
    )


@router.post("/ingest")
async def ingest_markdown_note(
    payload: IngestRequest,
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Chunk, embed, and persist a custom Markdown reference document into PostgreSQL/SQLite."""
    chunk_ids = await hybrid_retriever.ingest_custom_markdown(
        db=db,
        title=payload.title,
        markdown_text=payload.markdown,
        category=payload.category,
    )
    return {"ingested_chunks": len(chunk_ids), "chunk_ids": chunk_ids}
