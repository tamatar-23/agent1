"""Comprehensive tests for StateGraph mechanics, intent routing, starter problem validation, and corpus coverage."""

from __future__ import annotations

import pytest

from app.agent.graph import classify_intent_heuristic, compute_claim_groundedness
from app.agent.llm_gateway import strip_em_dashes
from app.agent.state_graph_compat import END, StateGraph
from app.rag.chunker import load_corpus_directory
from app.rag.hybrid_retriever import hybrid_retriever
from app.sandbox.ast_analyzer import analyze_python_code
from app.sandbox.problem_bank import PROBLEMS


class TestStateGraphEngine:
    @pytest.mark.asyncio
    async def test_conditional_loop_and_mermaid_export(self):
        async def step_a(state: dict) -> dict:
            return {"count": state.get("count", 0) + 1}

        async def step_b(state: dict) -> dict:
            return {"done": state["count"] >= 3}

        def branch(state: dict) -> str:
            return "exit" if state.get("done") else "retry"

        g = StateGraph(dict)
        g.add_node("a", step_a)
        g.add_node("b", step_b)
        g.set_entry_point("a")
        g.add_edge("a", "b")
        g.add_conditional_edges("b", branch, {"retry": "a", "exit": END})
        compiled = g.compile()

        mermaid = compiled.get_graph().draw_mermaid()
        assert "a" in mermaid and "b" in mermaid

        out = await compiled.ainvoke({"count": 0})
        assert out["count"] == 3
        assert out["done"] is True


class TestIntentHeuristicsAndGroundedness:
    @pytest.mark.parametrize(
        ("query", "has_code", "expected"),
        [
            ("What did you just recommend?", False, "memory_recall"),
            ("Can you summarize our chat?", False, "memory_recall"),
            ("Build me a study plan for trees", False, "study_architect"),
            ("What should I practice next in my curriculum?", False, "study_architect"),
            ("Review my code and check complexity", True, "code_review"),
            ("Why is my solution TLE?", True, "code_review"),
            ("Give me a hint, I am stuck on edge cases", True, "socratic_coach"),
            ("Explain Dijkstra shortest path invariant", False, None),
        ],
    )
    def test_intent_classifier_cases(self, query: str, has_code: bool, expected: str | None):
        assert classify_intent_heuristic(query, has_code=has_code) == expected

    def test_strip_em_dashes_replaces_cleanly(self):
        cleaned = strip_em_dashes("Invariant\u2014neverviolate\u2013bounds")
        assert "\u2014" not in cleaned
        assert "\u2013" not in cleaned

    def test_groundedness_penalizes_out_of_range_citation(self):
        hits = [{"content": "Binary search halves monotonic search space in O(log n)."}]
        good_score, _ = compute_claim_groundedness(
            "Binary search halves the monotonic search space [1].",
            hits,
            None,
            None,
            None,
            "concept_rag",
        )
        bad_score, issues = compute_claim_groundedness(
            "Binary search halves the monotonic search space [9].",
            hits,
            None,
            None,
            None,
            "concept_rag",
        )
        assert good_score > bad_score
        assert any("[9]" in item for item in issues)


class TestStarterCodeAndCorpusCompleteness:
    @pytest.mark.parametrize("problem_slug", [p.slug for p in PROBLEMS])
    def test_every_problem_starter_code_is_valid_safe_python(self, problem_slug: str):
        prob = next(p for p in PROBLEMS if p.slug == problem_slug)
        ast_res = analyze_python_code(prob.starter_code)
        assert ast_res.syntax_valid is True
        assert ast_res.is_safe is True
        assert prob.entry_point in (*ast_res.functions, *ast_res.classes)

    def test_all_thirty_guides_load_without_broken_fences(self):
        chunks = load_corpus_directory(hybrid_retriever.corpus_dir)
        doc_slugs = {c.doc_slug for c in chunks}
        assert len(doc_slugs) == 30
        assert len(chunks) >= 95
        for c in chunks:
            assert c.content.count("```") % 2 == 0
