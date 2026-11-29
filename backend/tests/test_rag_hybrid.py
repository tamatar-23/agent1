"""Unit and integration tests for Markdown chunking, BM25, Dense SVD, RRF, MMR, and IR metrics."""

from __future__ import annotations

import numpy as np
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.eval.metrics import hit_rate_at_k, ndcg_at_k, percentile, reciprocal_rank
from app.rag.bm25 import OkapiBM25Index, tokenize_technical
from app.rag.chunker import chunk_markdown_document, parse_frontmatter
from app.rag.embeddings import DenseEmbedder
from app.rag.hybrid_retriever import hybrid_retriever


class TestTokenizerAndBM25:
    def test_preserves_big_o_expressions(self):
        tokens = tokenize_technical("Heap merge runs in O(n log k) time vs O(n^2) scan.")
        assert "o(nlogk)" in tokens
        assert "o(n^2)" in tokens

    def test_filters_stopwords(self):
        tokens = tokenize_technical("the and is of for binary search")
        assert "the" not in tokens
        assert "binary" in tokens
        assert "search" in tokens

    def test_bm25_ranks_exact_match_first(self):
        idx = OkapiBM25Index()
        idx.fit(
            ["d1", "d2", "d3"],
            [
                "Binary search locates boundaries over monotonic predicates in O(log n).",
                "Kahn topological sort tracks vertex indegrees inside a queue.",
                "Floyd slow and fast pointers detect linked list cycles in O(1) space.",
            ],
        )
        ranked = idx.score_all("Kahn indegrees topological sort")
        assert ranked[0][0] == "d2"
        assert ranked[0][1] > ranked[1][1]

    def test_bm25_handles_empty_query(self):
        idx = OkapiBM25Index()
        idx.fit(["a", "b"], ["graph traversal", "dynamic programming"])
        ranked = idx.score_all("the a an")
        assert len(ranked) == 2
        assert ranked[0][1] == 0.0


class TestMarkdownChunker:
    def test_frontmatter_parsing(self):
        sample = "---\ntopic: Sliding Window\ncategory: Arrays\n---\n\n## Section A\nBody text."
        meta, body, offset = parse_frontmatter(sample)
        assert meta["topic"] == "Sliding Window"
        assert meta["category"] == "Arrays"
        assert body.startswith("\n## Section A") or body.startswith("## Section A")
        assert offset > 0

    def test_code_fences_never_split_in_half(self):
        code_lines = "\n".join(f"    x_{i} = {i}" for i in range(40))
        md = (
            "---\ntopic: Demo\ncategory: Test\n---\n\n"
            "## Template\nIntro paragraph.\n\n"
            f"```python\ndef demo():\n{code_lines}\n```\n\n"
            "Closing paragraph after fence."
        )
        chunks = chunk_markdown_document(md, doc_slug="demo", max_chars=450)
        assert len(chunks) >= 2
        for c in chunks:
            assert c.content.count("```") in (0, 2)


class TestDenseEmbedder:
    def test_vectors_are_l2_normalized_and_fixed_dim(self):
        emb = DenseEmbedder(dim=64)
        corpus = [
            "binary search monotonic predicate sorted array",
            "dijkstra shortest path priority queue non-negative weights",
            "sliding window contiguous subarray frequency counter",
            "knapsack dynamic programming backward capacity loop",
        ]
        vecs = emb.fit_transform(corpus)
        assert vecs.shape == (4, 64)
        norms = np.linalg.norm(vecs, axis=1)
        assert np.allclose(norms, 1.0, atol=1e-5)

        q_vec = emb.encode(["priority queue shortest path"])[0]
        sims = vecs @ q_vec
        assert int(np.argmax(sims)) == 1


class TestIRMetrics:
    def test_hit_rate_and_mrr(self):
        retrieved = ["two-pointers", "binary-search-monotonic", "heaps-priority-queues"]
        expected = {"binary-search-monotonic"}
        assert hit_rate_at_k(retrieved, expected, k=3) == 1.0
        assert hit_rate_at_k(retrieved, expected, k=1) == 0.0
        assert reciprocal_rank(retrieved, expected) == pytest.approx(0.5)

    def test_ndcg_bounds(self):
        assert ndcg_at_k(["a", "b", "c"], {"a"}, k=3) == pytest.approx(1.0)
        assert 0.5 < ndcg_at_k(["x", "a", "c"], {"a"}, k=3) < 1.0
        assert ndcg_at_k(["x", "y", "z"], {"a"}, k=3) == 0.0

    def test_percentile_helper(self):
        vals = [10.0, 20.0, 30.0, 40.0, 100.0]
        assert percentile(vals, 50) == 30.0
        assert percentile(vals, 95) == 100.0


@pytest.mark.asyncio
async def test_hybrid_search_and_custom_ingestion(db_session: AsyncSession):
    assert len(hybrid_retriever._chunks_by_id) >= 70
    res = await hybrid_retriever.search(
        db_session,
        query="Why must 1D 0/1 Knapsack iterate capacity backward?",
        top_k=4,
    )
    top_slugs = [h["doc_slug"] for h in res["hybrid"]]
    assert "2d-knapsack-dp" in top_slugs[:2]

    ids = await hybrid_retriever.ingest_custom_markdown(
        db_session,
        title="Fenwick Tree Notes",
        markdown_text="## Point Update\nFenwick trees use `idx += idx & -idx` for prefix updates in O(log n).",
    )
    assert len(ids) == 1
    custom_search = await hybrid_retriever.search(db_session, query="Fenwick tree prefix updates", top_k=3)
    assert any("fenwick" in h["doc_slug"] for h in custom_search["hybrid"])
