"""Problem bank inspection endpoints."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.sandbox.problem_bank import get_problem, list_public_problems

router = APIRouter(prefix="/api/problems", tags=["problems"])


@router.get("")
async def get_all_problems() -> dict:
    """List all curated studio problems with sample cases and target complexities."""
    items = list_public_problems()
    return {"count": len(items), "problems": items}


@router.get("/{slug}")
async def get_single_problem(slug: str) -> dict:
    """Fetch a single problem definition by slug."""
    prob = get_problem(slug)
    if prob is None:
        raise HTTPException(status_code=404, detail=f"Problem `{slug}` not found.")
    return prob.to_public_dict()
