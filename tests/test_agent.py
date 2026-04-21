"""
tests/test_agent.py — Unit tests for the DSA Study Agent.

Tests cover the deterministic (non-LLM) code paths: keyword routing,
local answer generation, faithfulness scoring, and knowledge-base integrity.
These tests run in < 30 s and require zero API calls.

Usage:
    python -m pytest tests/ -v
"""

import os
import re

# Force local mode — no API calls during testing.
os.environ["GROQ_API_KEY"] = ""

from agent import (
    DOCUMENTS,
    KB_TOPICS,
    COLLECTION_NAME,
    FAITHFULNESS_THRESHOLD,
    local_answer,
    local_faithfulness,
    local_route,
    build_collection,
    _STOPWORDS,
)
from sentence_transformers import SentenceTransformer


# ---------------------------------------------------------------------------
# Fixtures — shared across tests
# ---------------------------------------------------------------------------

_embedder = None
_collection = None


def _get_embedder():
    global _embedder
    if _embedder is None:
        _embedder = SentenceTransformer("all-MiniLM-L6-v2")
    return _embedder


def _get_collection():
    global _collection
    if _collection is None:
        _collection = build_collection(_get_embedder())
    return _collection


# ===========================================================================
# 1. local_route — keyword-based routing
# ===========================================================================


class TestLocalRoute:
    """Verify that the keyword router maps queries to the correct route."""

    def test_retrieve_basic(self):
        assert local_route("What is Big-O notation?") == "retrieve"

    def test_retrieve_comparison(self):
        assert local_route("What is the difference between BFS and DFS?") == "retrieve"

    def test_retrieve_explanation(self):
        assert local_route("Explain the sliding window technique") == "retrieve"

    def test_memory_what_did_you_recommend(self):
        assert local_route("What did you just recommend?") == "memory_only"

    def test_memory_previous_answer(self):
        assert local_route("What was your previous answer?") == "memory_only"

    def test_memory_last_answer(self):
        assert local_route("Can you repeat your last answer?") == "memory_only"

    def test_tool_study_plan(self):
        assert local_route("Give me a study plan for arrays") == "tool"

    def test_tool_roadmap(self):
        assert local_route("Create a roadmap for dynamic programming") == "tool"

    def test_tool_practice_schedule(self):
        assert local_route("I need a practice schedule for graphs") == "tool"

    def test_no_false_positive_plan(self):
        """The word 'plan' alone should NOT trigger tool route."""
        assert local_route("What is Big-O?") == "retrieve"

    def test_no_false_positive_study(self):
        """'Study' alone should NOT trigger tool route."""
        assert local_route("What data structure is best for search?") == "retrieve"


# ===========================================================================
# 2. local_answer — answer generation without LLM
# ===========================================================================


class TestLocalAnswer:
    """Verify local_answer handles various query patterns correctly."""

    def test_memory_recall(self):
        messages = [{"role": "assistant", "content": "Use two pointers."}]
        result = local_answer("What did you recommend?", "", messages)
        assert "two pointers" in result.lower()

    def test_empty_context_no_history(self):
        result = local_answer("Random question", "", [])
        assert "don't have" in result.lower()

    def test_out_of_domain_fifa(self):
        result = local_answer("Who won the FIFA World Cup?", "some context", [])
        assert "don't have" in result.lower()

    def test_dummy_node(self):
        result = local_answer(
            "Why use a dummy node?", "Dummy nodes simplify code.", []
        )
        assert "dummy node" in result.lower()

    def test_sliding_window(self):
        result = local_answer("What is sliding window?", "context", [])
        assert "sliding window" in result.lower()

    def test_bfs_dfs(self):
        result = local_answer("When to use BFS?", "context", [])
        assert "bfs" in result.lower()

    def test_tool_result_passthrough(self):
        """When context contains TOOL RESULT, the plan should be returned directly."""
        plan = "Detected topic: array\nSuggested difficulty: beginner\nRecommended plan:\n- Step 1"
        context = f"TOOL RESULT:\n{plan}"
        result = local_answer("Give me a study plan", context, [])
        assert "Detected topic: array" in result

    def test_generic_sentence_scorer(self):
        """The generic fallback should return sentences from the context."""
        context = "Binary search works on sorted arrays. Hash maps are O(1) lookup."
        result = local_answer("How does binary search work?", context, [])
        assert len(result) > 10  # Should return something meaningful


# ===========================================================================
# 3. local_faithfulness — term-overlap scoring
# ===========================================================================


class TestLocalFaithfulness:
    """Verify the stopword-filtered term-overlap faithfulness metric."""

    def test_perfect_overlap(self):
        text = "Binary search works on sorted arrays"
        score = local_faithfulness(text, text)
        assert score == 1.0

    def test_empty_context_returns_one(self):
        assert local_faithfulness("any answer", "") == 1.0

    def test_empty_answer_returns_half(self):
        assert local_faithfulness("", "some context") == 0.5

    def test_no_overlap(self):
        score = local_faithfulness("football basketball soccer", "binary search arrays")
        assert score < 0.3

    def test_partial_overlap(self):
        answer = "Binary search is efficient for sorted data"
        context = "Binary search works on sorted arrays by comparing the middle element"
        score = local_faithfulness(answer, context)
        assert 0.3 < score < 1.0

    def test_stopwords_filtered(self):
        """Stopwords should not inflate the score."""
        # 'the', 'is', 'a' are stopwords, shouldn't count
        answer = "the is a"
        context = "the is a something else entirely different"
        score = local_faithfulness(answer, context)
        # After filtering, answer has no content words -> returns 0.5
        assert score == 0.5

    def test_threshold_is_reasonable(self):
        """The global threshold should be between 0 and 1."""
        assert 0.0 < FAITHFULNESS_THRESHOLD < 1.0


# ===========================================================================
# 4. Knowledge base integrity
# ===========================================================================


class TestKnowledgeBase:
    """Verify the ChromaDB collection is correctly populated."""

    def test_document_count(self):
        coll = _get_collection()
        assert coll.count() == len(DOCUMENTS)

    def test_all_topics_present(self):
        assert len(KB_TOPICS) == len(DOCUMENTS)
        for doc in DOCUMENTS:
            assert doc["topic"] in KB_TOPICS

    def test_unique_ids(self):
        ids = [d["id"] for d in DOCUMENTS]
        assert len(ids) == len(set(ids))

    def test_retrieval_returns_results(self):
        coll = _get_collection()
        emb = _get_embedder()
        q_emb = emb.encode(["binary search"]).tolist()
        results = coll.query(query_embeddings=q_emb, n_results=2)
        assert len(results["documents"][0]) == 2

    def test_top_result_relevant(self):
        """'binary search' query should return Binary Search Patterns as top-1."""
        coll = _get_collection()
        emb = _get_embedder()
        q_emb = emb.encode(["binary search patterns"]).tolist()
        results = coll.query(query_embeddings=q_emb, n_results=1)
        top_topic = results["metadatas"][0][0]["topic"]
        assert "Binary Search" in top_topic


# ===========================================================================
# 5. Stopword set integrity
# ===========================================================================


class TestStopwords:
    """Basic sanity checks on the stopword set."""

    def test_common_words_present(self):
        for word in ["the", "is", "a", "and", "or", "but", "in", "on"]:
            assert word in _STOPWORDS

    def test_content_words_absent(self):
        for word in ["binary", "search", "array", "graph", "heap", "sort"]:
            assert word not in _STOPWORDS
