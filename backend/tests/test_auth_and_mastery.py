"""Tests for PBKDF2/JWT security primitives and SM-2 prerequisite DAG mastery."""

from __future__ import annotations

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.security import (
    create_jwt,
    decode_jwt,
    hash_password,
    hash_token,
    verify_password,
)
from app.db.models import Workspace
from app.mastery.skill_dag import SKILL_DAG
from app.mastery.spaced_rep import (
    build_curriculum_snapshot,
    record_topic_outcome,
    sm2_step,
)


class TestSecurityPrimitives:
    def test_pbkdf2_password_roundtrip(self):
        hashed = hash_password("correct-horse-battery-staple")
        assert hashed.startswith("pbkdf2_sha256$")
        assert verify_password("correct-horse-battery-staple", hashed) is True
        assert verify_password("wrong-password", hashed) is False

    def test_jwt_sign_and_tamper_rejection(self):
        token = create_jwt("user-123", "ada@camelcase.example")
        claims = decode_jwt(token)
        assert claims is not None
        assert claims["sub"] == "user-123"
        assert claims["email"] == "ada@camelcase.example"

        # Tamper with signature byte
        tampered = token[:-2] + ("AA" if not token.endswith("AA") else "BB")
        assert decode_jwt(tampered) is None


class TestSM2AndSkillDAG:
    def test_dag_has_valid_prerequisites(self):
        slugs = {n.slug for n in SKILL_DAG}
        assert len(slugs) == 16
        for node in SKILL_DAG:
            for pre in node.prerequisites:
                assert pre in slugs

    def test_sm2_interval_progression_and_reset_on_failure(self):
        ef, interval, reps = sm2_step(quality=5, easiness=2.5, interval_days=0, repetitions=0)
        assert reps == 1
        assert interval == 1
        assert ef >= 2.5

        ef2, interval2, reps2 = sm2_step(quality=5, easiness=ef, interval_days=interval, repetitions=reps)
        assert reps2 == 2
        assert interval2 == 4

        ef3, interval3, reps3 = sm2_step(quality=2, easiness=ef2, interval_days=interval2, repetitions=reps2)
        assert reps3 == 0
        assert interval3 == 1
        assert ef3 >= 1.3

    @pytest.mark.asyncio
    async def test_curriculum_snapshot_updates_on_submission(self, db_session: AsyncSession):
        ws = Workspace(guest_token_hash=hash_token("guest-secret-token-0123456789"))
        db_session.add(ws)
        await db_session.commit()
        await db_session.refresh(ws)

        initial = await build_curriculum_snapshot(db_session, ws.id)
        assert initial["readiness_score"] == 0.0
        assert initial["problems_solved_count"] == 0

        await record_topic_outcome(
            db_session,
            workspace_id=ws.id,
            topic_slug="arrays-hashing",
            quality=5,
            solved_problem_slug="two-sum",
        )
        updated = await build_curriculum_snapshot(db_session, ws.id)
        assert updated["readiness_score"] > 0.0
        assert "two-sum" in updated["solved_problem_slugs"]
