"""API endpoints for the 14-lesson beginner Python-to-DSA Academy and micro-drill runner."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.security import resolve_workspace
from app.db.models import User, Workspace
from app.db.session import get_db
from app.learn.curriculum import (
    build_learn_overview,
    get_lesson,
    normalize_completed_lessons,
)
from app.mastery.spaced_rep import build_curriculum_snapshot
from app.sandbox.executor import execute_problem_spec

router = APIRouter(prefix="/api/learn", tags=["learn"])


class LearnRunRequest(BaseModel):
    lesson_slug: str = Field(..., min_length=2, max_length=120)
    code: str = Field(..., min_length=1, max_length=25_000)


@router.get("")
async def get_learn_curriculum(
    resolved: tuple[Workspace, User | None, str | None] = Depends(resolve_workspace),
) -> dict:
    """Return all 4 tracks, 14 Python lessons, flowing graph edges, and completion state."""
    ws, _, _ = resolved
    completed = normalize_completed_lessons((ws.preferences_json or {}).get("completed_lessons", []))
    return build_learn_overview(completed)


@router.post("/run")
async def run_learn_micro_drill(
    payload: LearnRunRequest,
    db: AsyncSession = Depends(get_db),
    resolved: tuple[Workspace, User | None, str | None] = Depends(resolve_workspace),
) -> dict:
    """Execute a beginner Python micro-drill inside the isolated sandbox and persist completion."""
    lesson = get_lesson(payload.lesson_slug)
    if lesson is None:
        raise HTTPException(status_code=404, detail=f"Lesson '{payload.lesson_slug}' not found.")

    ws, _, _ = resolved
    spec = lesson.to_problem_spec()
    report = await execute_problem_spec(spec, payload.code, include_hidden=True)

    prefs = dict(ws.preferences_json or {})
    completed = normalize_completed_lessons(prefs.get("completed_lessons", []))

    newly_completed = False
    if report["status"] == "accepted" and lesson.slug not in completed:
        completed.append(lesson.slug)
        prefs["completed_lessons"] = completed
        ws.preferences_json = prefs
        await db.commit()
        newly_completed = True

    mastery_snapshot = await build_curriculum_snapshot(db, ws.id)
    return {
        **report,
        "lesson_slug": lesson.slug,
        "completed": lesson.slug in completed,
        "newly_completed": newly_completed,
        "completed_count": len(completed),
        "total_lessons": 14,
        "readiness_score": mastery_snapshot["readiness_score"],
        "python_track": mastery_snapshot["python_track"],
    }
