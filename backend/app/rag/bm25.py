"""Okapi BM25 lexical index with algorithmic complexity and symbol preservation."""

from __future__ import annotations

import math
import re
from collections import Counter

_COMPLEXITY_RE = re.compile(r"\bo\s*\(\s*[^)]+\s*\)", re.IGNORECASE)
_WORD_RE = re.compile(r"[a-z0-9_+#^-]+")

STOPWORDS: frozenset[str] = frozenset(
    {
        "a", "an", "the", "is", "are", "was", "were", "be", "been", "being",
        "have", "has", "had", "do", "does", "did", "will", "would", "could",
        "should", "may", "might", "can", "to", "of", "in", "for", "on", "with",
        "at", "by", "from", "as", "into", "about", "between", "through", "after",
        "before", "above", "below", "up", "down", "out", "over", "under", "then",
        "once", "here", "there", "when", "where", "why", "how", "all", "each",
        "every", "both", "few", "more", "most", "other", "some", "such", "no",
        "nor", "not", "only", "own", "same", "so", "than", "too", "very", "just",
        "because", "but", "and", "or", "if", "while", "that", "this", "it", "its",
        "i", "you", "we", "they", "what", "which", "who",
    }
)


def tokenize_technical(text: str) -> list[str]:
    """Tokenize text while keeping asymptotic expressions like `O(n log n)` intact."""
    lowered = text.lower()
    preserved: list[str] = []
    for match in _COMPLEXITY_RE.finditer(lowered):
        normalized = re.sub(r"\s+", "", match.group(0))
        preserved.append(normalized)

    words = [
        tok
        for tok in _WORD_RE.findall(lowered)
        if len(tok) > 1 and tok not in STOPWORDS
    ]
    return preserved + words


class OkapiBM25Index:
    """In-memory Okapi BM25 scorer over technical chunk tokens."""

    def __init__(self, k1: float = 1.5, b: float = 0.75) -> None:
        self.k1 = k1
        self.b = b
        self.doc_ids: list[str] = []
        self.doc_freqs: list[Counter[str]] = []
        self.doc_lens: list[int] = []
        self.avgdl: float = 1.0
        self.idf: dict[str, float] = {}

    def fit(self, doc_ids: list[str], texts: list[str]) -> None:
        """Build term-frequency and inverse-document-frequency tables."""
        self.doc_ids = list(doc_ids)
        self.doc_freqs = []
        self.doc_lens = []
        df: Counter[str] = Counter()

        for text in texts:
            tokens = tokenize_technical(text)
            counts = Counter(tokens)
            self.doc_freqs.append(counts)
            self.doc_lens.append(len(tokens))
            for term in counts:
                df[term] += 1

        n_docs = max(1, len(self.doc_ids))
        self.avgdl = (sum(self.doc_lens) / n_docs) if self.doc_lens else 1.0
        self.idf = {
            term: math.log(1.0 + (n_docs - freq + 0.5) / (freq + 0.5))
            for term, freq in df.items()
        }

    def score_all(self, query: str) -> list[tuple[str, float]]:
        """Score every indexed document against `query`, sorted descending."""
        q_tokens = tokenize_technical(query)
        if not q_tokens or not self.doc_ids:
            return [(doc_id, 0.0) for doc_id in self.doc_ids]

        scores: list[tuple[str, float]] = []
        for idx, doc_id in enumerate(self.doc_ids):
            freqs = self.doc_freqs[idx]
            dl = self.doc_lens[idx]
            denom_norm = self.k1 * (1.0 - self.b + self.b * (dl / max(1e-6, self.avgdl)))
            score = 0.0
            for term in q_tokens:
                tf = freqs.get(term, 0)
                if tf == 0:
                    continue
                idf_val = self.idf.get(term, 0.0)
                score += idf_val * ((tf * (self.k1 + 1.0)) / (tf + denom_norm))
            scores.append((doc_id, score))

        scores.sort(key=lambda pair: (-pair[1], pair[0]))
        return scores
