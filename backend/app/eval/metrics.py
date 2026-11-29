"""Information-retrieval and generation verification metrics (HitRate@k, MRR, NDCG@k)."""

from __future__ import annotations

import math
from statistics import median


def hit_rate_at_k(retrieved_doc_slugs: list[str], expected_doc_slugs: set[str], k: int = 3) -> float:
    """Return 1.0 if any expected document slug appears in top-k retrieved hits, else 0.0."""
    if not expected_doc_slugs:
        return 1.0
    top = retrieved_doc_slugs[:k]
    return 1.0 if any(slug in expected_doc_slugs for slug in top) else 0.0


def reciprocal_rank(retrieved_doc_slugs: list[str], expected_doc_slugs: set[str]) -> float:
    """Return 1/rank of the first relevant document slug, or 0.0 if absent."""
    if not expected_doc_slugs:
        return 1.0
    for idx, slug in enumerate(retrieved_doc_slugs, start=1):
        if slug in expected_doc_slugs:
            return 1.0 / idx
    return 0.0


def ndcg_at_k(retrieved_doc_slugs: list[str], expected_doc_slugs: set[str], k: int = 3) -> float:
    """Compute binary Normalized Discounted Cumulative Gain at rank k."""
    if not expected_doc_slugs:
        return 1.0
    dcg = 0.0
    seen_relevant: set[str] = set()
    for idx, slug in enumerate(retrieved_doc_slugs[:k], start=1):
        # Count each distinct expected document once so duplicates cannot exceed IDCG
        if slug in expected_doc_slugs and slug not in seen_relevant:
            seen_relevant.add(slug)
            dcg += 1.0 / math.log2(idx + 1)

    ideal_hits = min(k, len(expected_doc_slugs))
    idcg = sum(1.0 / math.log2(i + 1) for i in range(1, ideal_hits + 1))
    return (dcg / idcg) if idcg > 0 else 0.0


def percentile(values: list[float], p: float) -> float:
    """Return p-th percentile (0..100) from non-empty numeric values."""
    if not values:
        return 0.0
    if p == 50:
        return float(median(values))
    ordered = sorted(values)
    idx = min(len(ordered) - 1, max(0, math.ceil((p / 100.0) * len(ordered)) - 1))
    return float(ordered[idx])
