"""End-to-end API, SSE streaming, LangGraph routing, and repository copy hygiene tests."""

from __future__ import annotations

from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.main import app


@pytest.mark.asyncio
async def test_health_and_problems_endpoints(db_session: AsyncSession):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        h = await client.get("/api/health")
        assert h.status_code == 200
        h_json = h.json()
        assert h_json["status"] == "ok"
        assert h_json["problem_count"] >= 45
        assert h_json["indexed_chunks"] >= 95

        p = await client.get("/api/problems")
        assert p.status_code == 200
        assert p.json()["count"] >= 45

        single = await client.get("/api/problems/koko-eating-bananas")
        assert single.status_code == 200
        assert single.json()["entry_point"] == "min_eating_speed"


@pytest.mark.asyncio
async def test_guest_session_upgrade_to_jwt_preserves_workspace(db_session: AsyncSession):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # 1. Mint guest workspace
        s_resp = await client.post("/api/auth/session")
        assert s_resp.status_code == 200
        s_data = s_resp.json()
        guest_token = s_data["guest_token"]
        guest_ws_id = s_data["workspace_id"]
        assert guest_token is not None

        # 2. Submit valid Two Sum solution as guest
        sol = (
            "def two_sum(nums, target):\n"
            "    seen = {}\n"
            "    for i, v in enumerate(nums):\n"
            "        if target - v in seen: return [seen[target - v], i]\n"
            "        seen[v] = i\n"
        )
        sub = await client.post(
            "/api/sandbox/submit",
            headers={"X-Workspace-Token": guest_token},
            json={"problem_slug": "two-sum", "code": sol},
        )
        assert sub.status_code == 200
        assert sub.json()["status"] == "accepted"

        # 3. Register JWT account claiming the same guest workspace
        reg = await client.post(
            "/api/auth/register",
            headers={"X-Workspace-Token": guest_token},
            json={
                "email": "linus@camelcase.example",
                "display_name": "Linus",
                "password": "strong-password-123",
            },
        )
        assert reg.status_code == 200
        reg_data = reg.json()
        assert reg_data["workspace_id"] == guest_ws_id
        jwt = reg_data["access_token"]

        # 4. Fetch mastery using only Bearer JWT on a new device (no guest header)
        mast = await client.get(
            "/api/mastery",
            headers={"Authorization": f"Bearer {jwt}"},
        )
        assert mast.status_code == 200
        assert "two-sum" in mast.json()["solved_problem_slugs"]


@pytest.mark.asyncio
async def test_langgraph_multi_turn_routes_and_sse_stream(db_session: AsyncSession):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        s_data = (await client.post("/api/auth/session")).json()
        headers = {"X-Workspace-Token": s_data["guest_token"], "X-LLM-Provider": "local"}

        # Turn 1: Concept RAG
        t1 = await client.post(
            "/api/chat/turn",
            headers=headers,
            json={"question": "Why should BFS mark nodes visited at enqueue time?"},
        )
        assert t1.status_code == 200
        d1 = t1.json()
        assert d1["route"] == "concept_rag"
        assert d1["groundedness"] >= 0.75
        assert len(d1["citations"]) >= 1
        sid = d1["session_id"]

        # Turn 2: Persistent memory recall in the same session
        t2 = await client.post(
            "/api/chat/turn",
            headers=headers,
            json={"question": "What did you just recommend in your previous answer?", "session_id": sid},
        )
        assert t2.status_code == 200
        assert t2.json()["route"] == "memory_recall"
        assert "no earlier assistant response" not in t2.json()["answer"].lower()

        # Turn 3: Out-of-domain refusal
        t3 = await client.post(
            "/api/chat/turn",
            headers=headers,
            json={"question": "Give me a sourdough brioche baking schedule."},
        )
        assert t3.status_code == 200
        assert "outside the camelcase" in t3.json()["answer"].lower()

        # Turn 4: SSE Streaming verification
        async with client.stream(
            "POST",
            "/api/chat/stream",
            headers=headers,
            json={"question": "Build me a study plan for dynamic programming."},
        ) as sse_resp:
            assert sse_resp.status_code == 200
            body = (await sse_resp.aread()).decode("utf-8")
            assert "event: session" in body
            assert "event: node_complete" in body
            assert "event: token" in body
            assert "event: complete" in body

        # 5. Session list, session messages, and traces endpoints
        sess_list = await client.get("/api/chat/sessions", headers=headers)
        assert sess_list.status_code == 200
        assert len(sess_list.json()["sessions"]) >= 2

        sess_detail = await client.get(f"/api/chat/sessions/{sid}", headers=headers)
        assert sess_detail.status_code == 200
        assert len(sess_detail.json()["messages"]) == 4

        traces_resp = await client.get("/api/chat/traces", headers=headers)
        assert traces_resp.status_code == 200
        assert len(traces_resp.json()["traces"]) >= 2


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "rag_query",
    [
        "O(n log k) bounded min-heap vs full sort",
        "Floyd slow and fast pointer cycle entry",
        "Kahn topological sort indegree queue",
        "0-1 BFS deque appendleft binary weights",
    ],
)
async def test_rag_search_side_by_side_endpoint(db_session: AsyncSession, rag_query: str):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post("/api/rag/search", json={"query": rag_query, "top_k": 4})
        assert resp.status_code == 200
        payload = resp.json()
        assert len(payload["hybrid"]) == 4
        assert len(payload["dense_only"]) == 4
        assert len(payload["bm25_only"]) == 4


@pytest.mark.asyncio
async def test_manual_sm2_review_and_submission_history_endpoints(db_session: AsyncSession):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        s_data = (await client.post("/api/auth/session")).json()
        headers = {"X-Workspace-Token": s_data["guest_token"]}

        rev = await client.post(
            "/api/mastery/review",
            headers=headers,
            json={"topic_slug": "binary-search", "quality": 5},
        )
        assert rev.status_code == 200
        assert rev.json()["updated"]["interval_days"] >= 1

        run_resp = await client.post(
            "/api/sandbox/run",
            headers=headers,
            json={
                "problem_slug": "valid-parentheses",
                "code": (
                    "def is_valid(s: str) -> bool:\n"
                    "    pairs = {')': '(', ']': '[', '}': '{'}\n"
                    "    st = []\n"
                    "    for ch in s:\n"
                    "        if ch in pairs:\n"
                    "            if not st or st.pop() != pairs[ch]: return False\n"
                    "        else:\n"
                    "            st.append(ch)\n"
                    "    return not st\n"
                ),
            },
        )
        assert run_resp.status_code == 200
        assert run_resp.json()["status"] == "accepted"

        hist = await client.get("/api/sandbox/submissions/valid-parentheses", headers=headers)
        assert hist.status_code == 200
        assert len(hist.json()["submissions"]) == 1


@pytest.mark.asyncio
async def test_ast_endpoint_and_eval_cases_metadata(db_session: AsyncSession):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        ast_r = await client.post(
            "/api/sandbox/ast",
            json={"problem_slug": "two-sum", "code": "def two_sum(nums, target):\n    return [0, 1]\n"},
        )
        assert ast_r.status_code == 200
        assert ast_r.json()["estimated_time_complexity"] == "O(1)"

        ev = await client.get("/api/eval/cases")
        assert ev.status_code == 200
        assert ev.json()["count"] == 25


@pytest.mark.asyncio
async def test_login_existing_account_roundtrip(db_session: AsyncSession):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        reg = await client.post(
            "/api/auth/register",
            json={
                "email": "barbara@camelcase.example",
                "display_name": "Barbara",
                "password": "liskov-substitution-99",
            },
        )
        assert reg.status_code == 200

        bad = await client.post(
            "/api/auth/login",
            json={"email": "barbara@camelcase.example", "password": "wrong-password-99"},
        )
        assert bad.status_code == 401

        good = await client.post(
            "/api/auth/login",
            json={"email": "barbara@camelcase.example", "password": "liskov-substitution-99"},
        )
        assert good.status_code == 200
        assert good.json()["user"]["display_name"] == "Barbara"


def test_zero_em_dashes_across_authored_code_and_corpus():
    """Enforce the strict typography rule: zero em or en dashes in corpus, docs, and UI source."""
    repo_root = Path(__file__).resolve().parents[2]
    checked_dirs = [
        repo_root / "backend" / "app",
        repo_root / "frontend" / "src",
        repo_root / "docs",
    ]
    offenders: list[str] = []
    for folder in checked_dirs:
        for file_path in folder.rglob("*"):
            if not file_path.is_file() or file_path.suffix not in {".py", ".md", ".ts", ".tsx", ".css"}:
                continue
            text = file_path.read_text(encoding="utf-8")
            if "\u2014" in text or "\u2013" in text:
                offenders.append(str(file_path.relative_to(repo_root)))
    readme_text = (repo_root / "README.md").read_text(encoding="utf-8")
    if "\u2014" in readme_text or "\u2013" in readme_text:
        offenders.append("README.md")
    assert offenders == [], f"Found banned em/en dashes in: {offenders}"
