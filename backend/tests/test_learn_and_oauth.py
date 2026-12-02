"""Tests for the 14-lesson Python-to-DSA Academy, OAuth 2.0 flows, and NeetCode readiness breakdown."""

from __future__ import annotations

import ast
import re
from urllib.parse import parse_qs, urlparse

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.oauth import (
    OAuthProfile,
    create_oauth_state,
    sanitize_return_to,
    verify_oauth_state,
)
from app.learn.curriculum import LEARN_TRACKS, LESSONS
from app.main import app
from app.sandbox.executor import execute_problem_spec
from app.sandbox.problem_bank import PROBLEMS, get_problem


class TestPythonCurriculumIntegrity:
    def test_four_tracks_and_fourteen_lessons_structure(self):
        assert len(LEARN_TRACKS) == 4
        assert len(LESSONS) == 14
        assert [ls.number for ls in LESSONS] == list(range(1, 15))

        for lesson in LESSONS:
            ast.parse(lesson.starter_code)
            ast.parse(lesson.reference_solution)
            assert get_problem(lesson.next_studio_problem_slug) is not None
            assert len(lesson.flow_nodes) >= 3
            assert len(lesson.flow_edges) >= 2
            assert len(lesson.flow_steps) >= 3
            public = lesson.to_public_dict()
            assert "reference_solution" not in public

    @pytest.mark.asyncio
    @pytest.mark.parametrize("lesson", LESSONS, ids=[ls.slug for ls in LESSONS])
    async def test_every_lesson_reference_drill_passes_sandbox(self, lesson):
        report = await execute_problem_spec(
            lesson.to_problem_spec(),
            lesson.reference_solution,
            include_hidden=True,
        )
        assert report["status"] == "accepted", (
            f"Lesson {lesson.slug} failed: {report.get('error')} | {report.get('cases')}"
        )
        assert report["passed_count"] == len(lesson.test_cases)


class TestOAuthSecurityAndFlows:
    def test_oauth_state_roundtrip_and_tamper_rejection(self):
        state = create_oauth_state("github", guest_token="guest_abc1234567890123", return_to="/learn")
        claims = verify_oauth_state(state, expected_provider="github")
        assert claims is not None
        assert claims["guest_token"] == "guest_abc1234567890123"
        assert claims["return_to"] == "/learn"
        assert verify_oauth_state(state, expected_provider="google") is None

        tampered = state[:-2] + ("AA" if not state.endswith("AA") else "BB")
        assert verify_oauth_state(tampered) is None

    def test_sanitize_return_to_blocks_open_redirects(self):
        assert sanitize_return_to("/learn?lesson=returning-values") == "/learn?lesson=returning-values"
        assert sanitize_return_to("https://evil.example.com/phish") == "/studio"
        assert sanitize_return_to("//evil.example.com") == "/studio"
        assert sanitize_return_to("http://localhost:5173/learn") == "http://localhost:5173/learn"

    @pytest.mark.asyncio
    async def test_learn_drill_persistence_and_github_google_oauth_claim(
        self,
        db_session: AsyncSession,
        monkeypatch: pytest.MonkeyPatch,
    ):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://127.0.0.1:8000") as client:
            # 1. Provision guest workspace
            sess_resp = await client.post("/api/auth/session")
            assert sess_resp.status_code == 200
            guest_token = sess_resp.json()["guest_token"]
            guest_ws_id = sess_resp.json()["workspace_id"]
            headers = {"X-Workspace-Token": guest_token}

            # 2. Check NeetCode difficulty breakdown totals == 48
            mast_init = (await client.get("/api/mastery", headers=headers)).json()
            bd = mast_init["difficulty_breakdown"]
            assert bd["easy"]["total"] + bd["medium"]["total"] + bd["hard"]["total"] == len(PROBLEMS)
            assert mast_init["python_track"] == {
                "completed": 0,
                "total": 14,
                "completed_slugs": [],
            }

            # 3. Pass Lesson 02 (How Functions Return Values: Tuple Unpacking)
            lesson_two = LESSONS[1]
            run_resp = await client.post(
                "/api/learn/run",
                headers=headers,
                json={"lesson_slug": lesson_two.slug, "code": lesson_two.reference_solution},
            )
            assert run_resp.status_code == 200
            run_data = run_resp.json()
            assert run_data["status"] == "accepted"
            assert run_data["completed"] is True
            assert run_data["python_track"]["completed"] == 1
            assert run_data["readiness_score"] > 0.0

            # 4. Complete GitHub OAuth 2.0 flow via local dev-consent -> callback -> JWT claim
            auth_start = await client.get(
                "/api/auth/oauth/github/authorize",
                params={"guest_token": guest_token, "return_to": "/learn"},
                follow_redirects=False,
            )
            assert auth_start.status_code == 302
            consent_loc = auth_start.headers["location"]
            assert "/api/auth/oauth/github/dev-consent" in consent_loc

            consent_page = await client.get(consent_loc)
            assert consent_page.status_code == 200
            href_match = re.search(r'id="approve-oauth"\s+href="([^"]+)"', consent_page.text)
            assert href_match is not None
            callback_href = href_match.group(1).replace("&amp;", "&")

            cb_resp = await client.get(callback_href, follow_redirects=False)
            assert cb_resp.status_code == 302
            final_loc = cb_resp.headers["location"]
            assert final_loc.startswith("/learn#oauth_token=")
            jwt_token = final_loc.split("#oauth_token=", 1)[1]

            # 5. Verify signed JWT restores the exact claimed workspace and completed lesson!
            jwt_headers = {"Authorization": f"Bearer {jwt_token}"}
            restored = (await client.post("/api/auth/session", headers=jwt_headers)).json()
            assert restored["workspace_id"] == guest_ws_id
            assert restored["user"]["oauth_provider"] == "github"

            learn_after = (await client.get("/api/learn", headers=jwt_headers)).json()
            assert learn_after["completed_count"] == 1
            assert lesson_two.slug in learn_after["completed_slugs"]

            # 6. Verify Google OAuth 2.0 upstream callback exchange (mocked token exchange)
            async def fake_google_exchange(code: str, redirect_uri: str) -> OAuthProfile:
                assert code == "upstream-google-code"
                return OAuthProfile(
                    provider="google",
                    sub="google-sub-999",
                    email="grace.hopper@camelcase.example",
                    display_name="Grace Hopper",
                    avatar_url="https://example.com/grace.png",
                )

            monkeypatch.setattr("app.api.routes_auth.exchange_google_code", fake_google_exchange)
            google_state = create_oauth_state("google", guest_token="", return_to="/studio")
            google_cb = await client.get(
                "/api/auth/oauth/google/callback",
                params={"code": "upstream-google-code", "state": google_state},
                follow_redirects=False,
            )
            assert google_cb.status_code == 302
            parsed_cb = urlparse(google_cb.headers["location"])
            assert parsed_cb.path == "/studio"
            frag_qs = parse_qs(parsed_cb.fragment)
            assert "oauth_token" in frag_qs

            google_jwt = frag_qs["oauth_token"][0]
            google_sess = (
                await client.post(
                    "/api/auth/session",
                    headers={"Authorization": f"Bearer {google_jwt}"},
                )
            ).json()
            assert google_sess["user"]["email"] == "grace.hopper@camelcase.example"
            assert google_sess["user"]["oauth_provider"] == "google"
