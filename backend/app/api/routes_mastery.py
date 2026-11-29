"""Curriculum DAG and SM-2 spaced repetition endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.security import resolve_workspace
from app.db.models import User, Workspace
from app.db.session import get_db
from app.mastery.spaced_rep import build_curriculum_snapshot, record_topic_outcome

router = APIRouter(prefix="/api/mastery", tags=["mastery"])


class ManualReviewRequest(BaseModel):
    topic_slug: str = Field(..., min_length=2, max_length=64)
    quality: int = Field(..., ge=0, le=5)


@router.get("")
async def get_mastery_graph(
    db: AsyncSession = Depends(get_db),
    resolved: tuple[Workspace, User | None, str | None] = Depends(resolve_workspace),
) -> dict:
    """Return full 13-node prerequisite DAG, SM-2 schedule, and prioritized study queue."""
    ws, _, _ = resolved
    return await build_curriculum_snapshot(db, ws.id)


@router.post("/review")
async def record_manual_review(
    payload: ManualReviewRequest,
    db: AsyncSession = Depends(get_db),
    resolved: tuple[Workspace, User | None, str | None] = Depends(resolve_workspace),
) -> dict:
    """Log a self-assessed SM-2 topic drill review and return updated curriculum snapshot."""
    ws, _, _ = resolved
    update = await record_topic_outcome(
        db=db,
        workspace_id=ws.id,
        topic_slug=payload.topic_slug,
        quality=payload.quality,
    )
    snapshot = await build_curriculum_snapshot(db, ws.id)
    return {"updated": update, "curriculum": snapshot}
