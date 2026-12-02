"""SM-2 spaced repetition mastery engine persisted via SQLAlchemy AsyncSession."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import TopicMastery, Workspace
from app.learn.curriculum import LESSONS, normalize_completed_lessons
from app.mastery.skill_dag import SKILL_DAG, SKILL_MAP
from app.sandbox.problem_bank import PROBLEMS


def sm2_step(
    quality: int,
    easiness: float,
    interval_days: int,
    repetitions: int,
) -> tuple[float, int, int]:
    """Compute next (easiness_factor, interval_days, repetitions) for quality in 0..5."""
    q = max(0, min(5, quality))
    new_ef = easiness + (0.1 - (5 - q) * (0.08 + (5 - q) * 0.02))
    new_ef = max(1.3, round(new_ef, 4))

    if q < 3:
        return new_ef, 1, 0

    new_reps = repetitions + 1
    if new_reps == 1:
        next_interval = 1
    elif new_reps == 2:
        next_interval = 4
    else:
        next_interval = max(1, round(interval_days * new_ef))
    return new_ef, next_interval, new_reps


async def record_topic_outcome(
    db: AsyncSession,
    workspace_id: str,
    topic_slug: str,
    quality: int,
    solved_problem_slug: str | None = None,
) -> dict[str, Any]:
    """Update SM-2 topic mastery state in PostgreSQL/SQLite after a submission or review."""
    if topic_slug not in SKILL_MAP:
        topic_slug = "arrays-hashing"

    res = await db.execute(
        select(TopicMastery).where(
            TopicMastery.workspace_id == workspace_id,
            TopicMastery.topic_slug == topic_slug,
        )
    )
    row = res.scalar_one_or_none()
    now = datetime.now(UTC)

    if row is None:
        row = TopicMastery(
            workspace_id=workspace_id,
            topic_slug=topic_slug,
            easiness_factor=2.5,
            interval_days=0,
            repetitions=0,
            mastery_score=0.0,
            solved_slugs_json=[],
        )
        db.add(row)

    new_ef, next_interval, new_reps = sm2_step(
        quality=quality,
        easiness=row.easiness_factor,
        interval_days=row.interval_days,
        repetitions=row.repetitions,
    )
    row.easiness_factor = new_ef
    row.interval_days = next_interval
    row.repetitions = new_reps

    solved = list(row.solved_slugs_json or [])
    if solved_problem_slug and quality >= 4 and solved_problem_slug not in solved:
        solved.append(solved_problem_slug)
    row.solved_slugs_json = solved

    node = SKILL_MAP[topic_slug]
    coverage_ratio = (
        len([s for s in solved if s in node.problem_slugs]) / max(1, len(node.problem_slugs))
    )
    rep_bonus = min(1.0, new_reps / 3.0)
    if quality >= 3:
        target_score = round(min(100.0, 55.0 * coverage_ratio + 45.0 * rep_bonus + (quality - 3) * 5.0), 1)
        row.mastery_score = max(row.mastery_score * 0.7, target_score)
    else:
        row.mastery_score = round(max(10.0, row.mastery_score * 0.75), 1)

    row.next_review_at = now + timedelta(days=next_interval)
    row.updated_at = now
    await db.commit()
    await db.refresh(row)

    return {
        "topic_slug": row.topic_slug,
        "mastery_score": row.mastery_score,
        "interval_days": row.interval_days,
        "easiness_factor": row.easiness_factor,
        "repetitions": row.repetitions,
        "solved_slugs": row.solved_slugs_json,
        "next_review_at": row.next_review_at.isoformat() if row.next_review_at else None,
    }


async def build_curriculum_snapshot(db: AsyncSession, workspace_id: str) -> dict[str, Any]:
    """Compute DAG nodes, readiness score, overdue reviews, and prioritized next problems."""
    rows = (
        await db.execute(select(TopicMastery).where(TopicMastery.workspace_id == workspace_id))
    ).scalars().all()
    by_slug = {r.topic_slug: r for r in rows}
    now = datetime.now(UTC)

    nodes_out: list[dict[str, Any]] = []
    edges_out: list[dict[str, str]] = []
    solved_all: set[str] = set()
    score_sum = 0.0

    for node in SKILL_DAG:
        for prereq in node.prerequisites:
            edges_out.append({"source": prereq, "target": node.slug})

        row = by_slug.get(node.slug)
        score = float(row.mastery_score) if row else 0.0
        solved = list(row.solved_slugs_json) if row and row.solved_slugs_json else []
        solved_all.update(solved)
        score_sum += score

        review_due = False
        next_rev_iso = None
        if row and row.next_review_at:
            rev_dt = (
                row.next_review_at
                if row.next_review_at.tzinfo
                else row.next_review_at.replace(tzinfo=UTC)
            )
            review_due = rev_dt <= now
            next_rev_iso = rev_dt.isoformat()

        prereqs_ready = all(
            (by_slug.get(p).mastery_score >= 40.0 if by_slug.get(p) else False)
            for p in node.prerequisites
        ) or not node.prerequisites

        if review_due:
            status = "review_due"
        elif score >= 80.0:
            status = "mastered"
        elif score >= 40.0:
            status = "in_progress"
        elif prereqs_ready:
            status = "ready"
        else:
            status = "locked"

        nodes_out.append(
            {
                **node.to_dict(),
                "mastery_score": round(score, 1),
                "status": status,
                "solved_slugs": solved,
                "review_due": review_due,
                "next_review_at": next_rev_iso,
                "interval_days": row.interval_days if row else 0,
            }
        )

    ws_row = (
        await db.execute(select(Workspace).where(Workspace.id == workspace_id))
    ).scalar_one_or_none()
    completed_lessons = normalize_completed_lessons(
        (ws_row.preferences_json or {}).get("completed_lessons", []) if ws_row else []
    )
    python_track_total = len(LESSONS)
    python_track_pct = (len(completed_lessons) / max(1, python_track_total)) * 100.0

    dag_readiness = score_sum / len(SKILL_DAG)
    readiness = round(min(100.0, 0.85 * dag_readiness + 0.15 * python_track_pct), 1)

    difficulty_breakdown: dict[str, dict[str, int]] = {
        "easy": {"solved": 0, "total": 0},
        "medium": {"solved": 0, "total": 0},
        "hard": {"solved": 0, "total": 0},
    }
    for prob in PROBLEMS:
        bucket = prob.difficulty.strip().lower()
        if bucket not in difficulty_breakdown:
            bucket = "medium"
        difficulty_breakdown[bucket]["total"] += 1
        if prob.slug in solved_all:
            difficulty_breakdown[bucket]["solved"] += 1

    # Rank highest-leverage recommendations: overdue first, then unlocked low-mastery tiers
    priority_candidates = sorted(
        nodes_out,
        key=lambda n: (
            0 if n["status"] == "review_due" else (1 if n["status"] in ("ready", "in_progress") else 2),
            n["tier"],
            n["mastery_score"],
        ),
    )

    recommendations: list[dict[str, Any]] = []
    for item in priority_candidates[:4]:
        unsolved = [p for p in item["problem_slugs"] if p not in solved_all]
        next_prob = unsolved[0] if unsolved else item["problem_slugs"][0]
        reason = (
            "Scheduled SM-2 review is due now."
            if item["review_due"]
            else (
                "Prerequisites satisfied; strengthens foundational bottleneck."
                if item["mastery_score"] < 40.0
                else "Advance from partial familiarity to fluency."
            )
        )
        recommendations.append(
            {
                "topic_slug": item["slug"],
                "topic_title": item["title"],
                "mastery_score": item["mastery_score"],
                "recommended_problem_slug": next_prob,
                "reason": reason,
            }
        )

    return {
        "readiness_score": readiness,
        "problems_solved_count": len(solved_all),
        "total_problems_count": len(PROBLEMS),
        "solved_problem_slugs": sorted(solved_all),
        "difficulty_breakdown": difficulty_breakdown,
        "python_track": {
            "completed": len(completed_lessons),
            "total": python_track_total,
            "completed_slugs": completed_lessons,
        },
        "nodes": nodes_out,
        "edges": edges_out,
        "recommendations": recommendations,
    }
