"""Benchmark suite trigger and metadata endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.eval.suite import execute_evaluation_suite, list_eval_cases_metadata

router = APIRouter(prefix="/api/eval", tags=["eval"])

_LATEST_REPORT: dict | None = None


@router.get("/cases")
async def get_eval_suite_metadata() -> dict:
    """Return the 25 benchmark test definitions and any cached run summary."""
    cases = list_eval_cases_metadata()
    return {"count": len(cases), "cases": cases, "latest_report": _LATEST_REPORT}


@router.post("/run")
async def run_eval_benchmark(db: AsyncSession = Depends(get_db)) -> dict:
    """Execute all 25 evaluation cases live and cache the resulting metrics report."""
    global _LATEST_REPORT
    _LATEST_REPORT = await execute_evaluation_suite(db)
    return _LATEST_REPORT
