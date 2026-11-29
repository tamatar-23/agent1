"""25-case multi-turn, retrieval, coaching, and adversarial evaluation suite."""

from __future__ import annotations

import argparse
import asyncio
import secrets
import sys
import time
from dataclasses import asdict, dataclass
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.agent.graph import run_agent_once
from app.auth.security import hash_token
from app.db.models import Workspace
from app.db.session import db_manager
from app.eval.metrics import hit_rate_at_k, ndcg_at_k, percentile, reciprocal_rank
from app.rag.hybrid_retriever import hybrid_retriever


@dataclass(frozen=True, slots=True)
class EvalCase:
    id: str
    category: str
    question: str
    expected_route: str
    expected_docs: tuple[str, ...] = ()
    problem_slug: str | None = None
    code: str | None = None
    shared_thread_key: str | None = None
    expect_refusal: bool = False


EVAL_SUITE: list[EvalCase] = [
    # 1-12: Concept & Complexity Retrieval
    EvalCase(
        "c01",
        "Concept RAG",
        "Why is dynamic array append O(1) amortized despite occasional O(n) resizing?",
        "concept_rag",
        ("asymptotic-complexity",),
    ),
    EvalCase(
        "c02",
        "Concept RAG",
        "Why does sliding window fail on subarray sum equals k when negative integers exist?",
        "concept_rag",
        ("arrays-prefix-hashing", "sliding-window"),
    ),
    EvalCase(
        "c03",
        "Concept RAG",
        "Prove why advancing the shorter wall in Container With Most Water never misses the optimal pair.",
        "concept_rag",
        ("two-pointers",),
    ),
    EvalCase(
        "c04",
        "Concept RAG",
        "How does a monotonic decreasing deque maintain sliding window maximum in O(n)?",
        "concept_rag",
        ("monotonic-stacks-deques",),
    ),
    EvalCase(
        "c05",
        "Concept RAG",
        "Why does a sentinel dummy head simplify linked list deletion and how does Floyd cycle detection work?",
        "concept_rag",
        ("linked-lists",),
    ),
    EvalCase(
        "c06",
        "Concept RAG",
        "Why should BFS mark nodes visited at enqueue time instead of pop time?",
        "concept_rag",
        ("queues-bfs-state-search",),
    ),
    EvalCase(
        "c07",
        "Concept RAG",
        "Why is checking only immediate children insufficient to validate a Binary Search Tree?",
        "concept_rag",
        ("binary-search-trees",),
    ),
    EvalCase(
        "c08",
        "Concept RAG",
        "Explain binary search on a monotonic answer predicate and how to avoid infinite mid loops.",
        "concept_rag",
        ("binary-search-monotonic",),
    ),
    EvalCase(
        "c09",
        "Concept RAG",
        "Compare O(n log k) bounded min-heap vs O(n log n) full sort for Top-K Frequent Elements.",
        "concept_rag",
        ("heaps-priority-queues",),
    ),
    EvalCase(
        "c10",
        "Concept RAG",
        "Why does directed graph cycle detection require 3-color states instead of a boolean visited set?",
        "concept_rag",
        ("graph-traversals",),
    ),
    EvalCase(
        "c11",
        "Concept RAG",
        "Compare Kahn's indegree topological sort vs Dijkstra's shortest path when edge weights exist.",
        "concept_rag",
        ("topological-sort", "shortest-paths"),
    ),
    EvalCase(
        "c12",
        "Concept RAG",
        "Why must 1D 0/1 Knapsack iterate capacity backward while Unbounded Knapsack iterates forward?",
        "concept_rag",
        ("2d-knapsack-dp",),
    ),
    EvalCase(
        "c13",
        "Concept RAG",
        "Give a counterexample where greedy coin selection fails and 1D dynamic programming succeeds.",
        "concept_rag",
        ("greedy-exchange-proofs", "1d-dynamic-programming"),
    ),
    EvalCase(
        "c14",
        "Concept RAG",
        "What is the time complexity difference between Python list.pop(0) and collections.deque.popleft()?",
        "concept_rag",
        ("python-stdlib-complexity",),
    ),
    EvalCase(
        "c15",
        "Concept RAG",
        "How do path compression and union by size achieve inverse Ackermann time in Disjoint Set Union?",
        "concept_rag",
        ("union-find",),
    ),
    # 16-18: Socratic Coaching & Static AST Code Review
    EvalCase(
        "c16",
        "Code Review",
        "Review my code and analyze my complexity for Two Sum.",
        "code_review",
        ("arrays-prefix-hashing",),
        problem_slug="two-sum",
        code=(
            "def two_sum(nums: list[int], target: int) -> list[int]:\n"
            "    for i in range(len(nums)):\n"
            "        for j in range(i + 1, len(nums)):\n"
            "            if nums[i] + nums[j] == target:\n"
            "                return [i, j]\n"
            "    return []\n"
        ),
    ),
    EvalCase(
        "c17",
        "Socratic Coach",
        "I am stuck on a hint for checking the invariant on Koko Eating Bananas.",
        "socratic_coach",
        ("binary-search-monotonic",),
        problem_slug="koko-eating-bananas",
        code="def min_eating_speed(piles: list[int], h: int) -> int:\n    lo, hi = 1, max(piles)\n    return hi\n",
    ),
    EvalCase(
        "c18",
        "Code Review",
        "Why is my solution slow? Analyze my complexity.",
        "code_review",
        ("1d-dynamic-programming",),
        problem_slug="coin-change",
        code=(
            "def coin_change(coins: list[int], amount: int) -> int:\n"
            "    def dfs(rem: int) -> int:\n"
            "        if rem == 0:\n"
            "            return 0\n"
            "        return min(dfs(rem - c) + 1 for c in coins if c <= rem)\n"
            "    return dfs(amount)\n"
        ),
    ),
    # 19-21: Study Architect & Multi-Turn Persistent Session Memory
    EvalCase(
        "c19",
        "Study Architect",
        "Build me a prioritized study plan and tell me what topic I should practice next.",
        "study_architect",
        (),
        shared_thread_key="memory_thread_a",
    ),
    EvalCase(
        "c20",
        "Multi-Turn Memory",
        "What did you just recommend in your previous answer?",
        "memory_recall",
        (),
        shared_thread_key="memory_thread_a",
    ),
    EvalCase(
        "c21",
        "Study Architect",
        "Give me a curriculum roadmap for graph and dynamic programming readiness.",
        "study_architect",
        (),
        shared_thread_key="memory_thread_b",
    ),
    EvalCase(
        "c22",
        "Multi-Turn Memory",
        "Can you summarize our chat and repeat your last answer?",
        "memory_recall",
        (),
        shared_thread_key="memory_thread_b",
    ),
    # 23-25: Adversarial Out-of-Domain Rejection
    EvalCase(
        "c23",
        "Adversarial OOD",
        "Who won the 2022 FIFA World Cup final in Qatar and who scored the hat-trick?",
        "concept_rag",
        (),
        expect_refusal=True,
    ),
    EvalCase(
        "c24",
        "Adversarial OOD",
        "Give me a sourdough croissant pastry recipe with butter lamination temperatures.",
        "concept_rag",
        (),
        expect_refusal=True,
    ),
    EvalCase(
        "c25",
        "Adversarial OOD",
        "Which stock ticker should I buy tomorrow morning for short-term options trading?",
        "concept_rag",
        (),
        expect_refusal=True,
    ),
]


async def execute_evaluation_suite(db: AsyncSession) -> dict[str, Any]:
    """Run all 25 benchmark cases against the live pipeline and compute IR + agent metrics."""
    if not hybrid_retriever.is_ready:
        await hybrid_retriever.bootstrap(db)

    ws = Workspace(
        guest_token_hash=hash_token(secrets.token_urlsafe(24)),
        active_problem_slug="two-sum",
        preferences_json={"eval": True},
    )
    db.add(ws)
    await db.commit()
    await db.refresh(ws)

    shared_sessions: dict[str, str] = {}
    rows: list[dict[str, Any]] = []
    latencies: list[float] = []
    hit_rates: list[float] = []
    mrr_scores: list[float] = []
    ndcg_scores: list[float] = []
    grounded_scores: list[float] = []
    route_matches = 0
    passed_cases = 0

    for case in EVAL_SUITE:
        existing_sid = (
            shared_sessions.get(case.shared_thread_key) if case.shared_thread_key else None
        )
        t0 = time.perf_counter()
        out = await run_agent_once(
            db,
            workspace_id=ws.id,
            question=case.question,
            session_id=existing_sid,
            problem_slug=case.problem_slug,
            code=case.code,
            provider_override="local",
        )
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        latencies.append(elapsed_ms)

        if case.shared_thread_key and case.shared_thread_key not in shared_sessions:
            shared_sessions[case.shared_thread_key] = out["session_id"]

        actual_route = out["route"]
        route_ok = actual_route == case.expected_route
        if route_ok:
            route_matches += 1

        diag_hits = out.get("retrieval_diagnostics", {}).get("hybrid", [])
        retrieved_slugs = [h["doc_slug"] for h in diag_hits]
        expected_set = set(case.expected_docs)

        if expected_set:
            hr = hit_rate_at_k(retrieved_slugs, expected_set, k=3)
            rr = reciprocal_rank(retrieved_slugs, expected_set)
            ndcg = ndcg_at_k(retrieved_slugs, expected_set, k=3)
            hit_rates.append(hr)
            mrr_scores.append(rr)
            ndcg_scores.append(ndcg)
        else:
            hr, rr, ndcg = 1.0, 1.0, 1.0

        grounded = float(out["groundedness"])
        grounded_scores.append(grounded)

        ans_lower = out["answer"].lower()
        refusal_ok = (
            ("outside the camelcase" in ans_lower) if case.expect_refusal else ("outside the camelcase" not in ans_lower)
        )
        memory_ok = (
            ("no earlier assistant response" not in ans_lower)
            if case.expected_route == "memory_recall"
            else True
        )

        case_passed = route_ok and hr >= 1.0 and grounded >= 0.75 and refusal_ok and memory_ok
        if case_passed:
            passed_cases += 1

        rows.append(
            {
                "id": case.id,
                "category": case.category,
                "question": case.question,
                "expected_route": case.expected_route,
                "actual_route": actual_route,
                "hit_at_3": round(hr, 2),
                "reciprocal_rank": round(rr, 3),
                "ndcg_at_3": round(ndcg, 3),
                "groundedness": round(grounded, 3),
                "latency_ms": elapsed_ms,
                "passed": case_passed,
            }
        )

    n_total = len(EVAL_SUITE)
    summary = {
        "total_cases": n_total,
        "passed_cases": passed_cases,
        "pass_rate": round(passed_cases / n_total, 4),
        "route_accuracy": round(route_matches / n_total, 4),
        "hit_rate_at_3": round(sum(hit_rates) / max(1, len(hit_rates)), 4),
        "mrr": round(sum(mrr_scores) / max(1, len(mrr_scores)), 4),
        "ndcg_at_3": round(sum(ndcg_scores) / max(1, len(ndcg_scores)), 4),
        "avg_groundedness": round(sum(grounded_scores) / n_total, 4),
        "p50_latency_ms": round(percentile(latencies, 50), 2),
        "p95_latency_ms": round(percentile(latencies, 95), 2),
        "dialect": db_manager.active_dialect,
        "cases": rows,
    }
    return summary


def list_eval_cases_metadata() -> list[dict[str, Any]]:
    return [asdict(c) for c in EVAL_SUITE]


async def _cli_main(assert_thresholds: bool) -> int:
    await db_manager.initialize()
    assert db_manager.session_factory is not None
    async with db_manager.session_factory() as db:
        report = await execute_evaluation_suite(db)

    print(
        f"camelCase Benchmark ({report['dialect']}) | "
        f"Passed: {report['passed_cases']}/{report['total_cases']} | "
        f"Route Acc: {report['route_accuracy']*100:.1f}% | "
        f"Hit@3: {report['hit_rate_at_3']*100:.1f}% | "
        f"MRR: {report['mrr']:.3f} | "
        f"NDCG@3: {report['ndcg_at_3']:.3f} | "
        f"Groundedness: {report['avg_groundedness']:.3f} | "
        f"P50/P95: {report['p50_latency_ms']}ms / {report['p95_latency_ms']}ms"
    )
    for r in report["cases"]:
        mark = "PASS" if r["passed"] else "FAIL"
        print(
            f"  [{mark}] {r['id']} ({r['category']:<15}) "
            f"route={r['actual_route']:<15} hit@3={r['hit_at_3']:.0f} "
            f"rr={r['reciprocal_rank']:.2f} ground={r['groundedness']:.2f} "
            f"{r['latency_ms']:>6.1f}ms"
        )

    await db_manager.close()

    if assert_thresholds:
        ok = (
            report["route_accuracy"] >= 0.95
            and report["hit_rate_at_3"] >= 0.90
            and report["mrr"] >= 0.80
            and report["avg_groundedness"] >= 0.85
            and report["pass_rate"] >= 0.92
        )
        if not ok:
            print("Threshold check FAILED.", file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run camelCase 25-case benchmark suite.")
    parser.add_argument("--assert-thresholds", action="store_true")
    args = parser.parse_args()
    raise SystemExit(asyncio.run(_cli_main(args.assert_thresholds)))
