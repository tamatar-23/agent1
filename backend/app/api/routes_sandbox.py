"""Isolated Python sandbox execution and submission endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.security import resolve_workspace
from app.db.models import CodeSubmission, User, Workspace
from app.db.session import get_db
from app.mastery.spaced_rep import record_topic_outcome
from app.sandbox.ast_analyzer import analyze_python_code
from app.sandbox.executor import execute_candidate_code
from app.sandbox.problem_bank import get_problem

router = APIRouter(prefix="/api/sandbox", tags=["sandbox"])


class CodeRunRequest(BaseModel):
    problem_slug: str = Field(..., min_length=2, max_length=80)
    code: str = Field(..., min_length=1, max_length=25_000)


@router.post("/ast")
async def inspect_ast_only(payload: CodeRunRequest) -> dict:
    """Run static Python AST security and complexity inspection without executing tests."""
    return analyze_python_code(payload.code).to_dict()


@router.post("/run")
async def run_sample_tests(
    payload: CodeRunRequest,
    db: AsyncSession = Depends(get_db),
    resolved: tuple[Workspace, User | None, str | None] = Depends(resolve_workspace),
) -> dict:
    """Execute candidate code against visible sample test cases."""
    prob = get_problem(payload.problem_slug)
    if prob is None:
        raise HTTPException(status_code=404, detail=f"Problem `{payload.problem_slug}` not found.")

    ws, _, _ = resolved
    ws.active_problem_slug = prob.slug
    report = await execute_candidate_code(prob.slug, payload.code, include_hidden=False)

    sub = CodeSubmission(
        workspace_id=ws.id,
        problem_slug=prob.slug,
        mode="run",
        code=payload.code,
        passed_count=report["passed_count"],
        total_count=report["total_count"],
        status=report["status"],
        runtime_ms=report["runtime_ms"],
        ast_analysis_json=report["ast_analysis"],
    )
    db.add(sub)
    await db.commit()
    return {**report, "submission_id": sub.id, "mode": "run"}


@router.post("/submit")
async def submit_full_suite(
    payload: CodeRunRequest,
    db: AsyncSession = Depends(get_db),
    resolved: tuple[Workspace, User | None, str | None] = Depends(resolve_workspace),
) -> dict:
    """Execute candidate code against both sample and hidden edge cases and update SM-2 mastery."""
    prob = get_problem(payload.problem_slug)
    if prob is None:
        raise HTTPException(status_code=404, detail=f"Problem `{payload.problem_slug}` not found.")

    ws, _, _ = resolved
    ws.active_problem_slug = prob.slug
    report = await execute_candidate_code(prob.slug, payload.code, include_hidden=True)

    sub = CodeSubmission(
        workspace_id=ws.id,
        problem_slug=prob.slug,
        mode="submit",
        code=payload.code,
        passed_count=report["passed_count"],
        total_count=report["total_count"],
        status=report["status"],
        runtime_ms=report["runtime_ms"],
        ast_analysis_json=report["ast_analysis"],
    )
    db.add(sub)
    await db.commit()

    # Map submission outcome to SM-2 recall quality (0..5)
    total = max(1, report["total_count"])
    ratio = report["passed_count"] / total
    if report["status"] == "accepted":
        ast_obs = report.get("ast_analysis", {}).get("observations", [])
        quality = 5 if not ast_obs else 4
        solved_slug: str | None = prob.slug
    elif ratio >= 0.5:
        quality = 3
        solved_slug = None
    else:
        quality = 2
        solved_slug = None

    mastery_update = await record_topic_outcome(
        db=db,
        workspace_id=ws.id,
        topic_slug=prob.topic_slug,
        quality=quality,
        solved_problem_slug=solved_slug,
    )
    return {
        **report,
        "submission_id": sub.id,
        "mode": "submit",
        "mastery_update": mastery_update,
    }


@router.get("/submissions/{problem_slug}")
async def list_recent_submissions(
    problem_slug: str,
    db: AsyncSession = Depends(get_db),
    resolved: tuple[Workspace, User | None, str | None] = Depends(resolve_workspace),
) -> dict:
    """Return latest submissions for a problem within the caller's workspace."""
    ws, _, _ = resolved
    rows = (
        await db.execute(
            select(CodeSubmission)
            .where(
                CodeSubmission.workspace_id == ws.id,
                CodeSubmission.problem_slug == problem_slug,
            )
            .order_by(CodeSubmission.created_at.desc())
            .limit(10)
        )
    ).scalars().all()
    return {
        "submissions": [
            {
                "id": r.id,
                "mode": r.mode,
                "status": r.status,
                "passed_count": r.passed_count,
                "total_count": r.total_count,
                "runtime_ms": r.runtime_ms,
                "estimated_time": (r.ast_analysis_json or {}).get("estimated_time_complexity", ""),
                "created_at": r.created_at.isoformat(),
            }
            for r in rows
        ]
    }
