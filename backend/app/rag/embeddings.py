"""First-principles Dense Embedder using sublinear word/subword TF-IDF and numpy SVD."""

from __future__ import annotations

import math
import re
from collections import Counter

import numpy as np

_WORD_RE = re.compile(r"[a-z0-9_+#^-]+")


def _extract_features(text: str) -> Counter[str]:
    """Extract word unigrams, word bigrams, and character 4-grams for semantic matching."""
    lowered = text.lower()
    words = [w for w in _WORD_RE.findall(lowered) if len(w) > 1]
    feats: Counter[str] = Counter()

    for w in words:
        feats[f"w:{w}"] += 1
        padded = f" {w} "
        if len(padded) >= 4:
            for i in range(len(padded) - 3):
                feats[f"c:{padded[i : i + 4]}"] += 1

    for i in range(len(words) - 1):
        feats[f"b:{words[i]}_{words[i + 1]}"] += 1

    return feats


class DenseEmbedder:
    """Produces L2-normalized fixed-dimension semantic vectors using pure numpy SVD."""

    def __init__(self, dim: int = 128, max_vocab: int = 8000) -> None:
        self.dim = dim
        self.max_vocab = max_vocab
        self._vocab: dict[str, int] = {}
        self._idf: np.ndarray | None = None
        self._components: np.ndarray | None = None
        self._fitted = False

    def fit_transform(self, texts: list[str]) -> np.ndarray:
        """Fit sublinear TF-IDF + SVD projection space on corpus texts and return (N, dim) vectors."""
        if not texts:
            return np.zeros((0, self.dim), dtype=np.float32)

        doc_counters = [_extract_features(t) for t in texts]
        df: Counter[str] = Counter()
        for cnt in doc_counters:
            for feat in cnt:
                df[feat] += 1

        # Keep highest-frequency informative features up to max_vocab
        most_common = [feat for feat, _ in df.most_common(self.max_vocab)]
        self._vocab = {feat: idx for idx, feat in enumerate(most_common)}

        n_docs = len(texts)
        v_size = max(1, len(self._vocab))
        idf = np.ones(v_size, dtype=np.float32)
        for feat, idx in self._vocab.items():
            idf[idx] = math.log((1.0 + n_docs) / (1.0 + df[feat])) + 1.0
        self._idf = idf

        tfidf = self._build_tfidf_matrix(doc_counters)

        # Compute compact SVD: X = U * S * Vt, projection P = Vt[:k].T of shape (V, k)
        _, _, vt = np.linalg.svd(tfidf, full_matrices=False)
        k = min(self.dim, vt.shape[0])
        self._components = vt[:k].T.astype(np.float32)
        projected = tfidf @ self._components
        self._fitted = True
        return self._pad_and_normalize(projected)

    def encode(self, texts: list[str]) -> np.ndarray:
        """Project query or custom document texts into the fitted (N, dim) semantic vector space."""
        if not self._fitted or self._components is None:
            raise RuntimeError("DenseEmbedder must be fitted before calling encode().")
        doc_counters = [_extract_features(t) for t in texts]
        tfidf = self._build_tfidf_matrix(doc_counters)
        projected = tfidf @ self._components
        return self._pad_and_normalize(projected)

    def _build_tfidf_matrix(self, doc_counters: list[Counter[str]]) -> np.ndarray:
        assert self._idf is not None
        v_size = max(1, len(self._vocab))
        mat = np.zeros((len(doc_counters), v_size), dtype=np.float32)
        for row_idx, cnt in enumerate(doc_counters):
            for feat, tf in cnt.items():
                col_idx = self._vocab.get(feat)
                if col_idx is not None and tf > 0:
                    mat[row_idx, col_idx] = (1.0 + math.log(tf)) * self._idf[col_idx]
        norms = np.linalg.norm(mat, axis=1, keepdims=True)
        norms = np.where(norms < 1e-8, 1.0, norms)
        return mat / norms

    def _pad_and_normalize(self, mat: np.ndarray) -> np.ndarray:
        if mat.shape[1] < self.dim:
            pad = np.zeros((mat.shape[0], self.dim - mat.shape[1]), dtype=np.float32)
            mat = np.hstack([mat, pad])
        elif mat.shape[1] > self.dim:
            mat = mat[:, : self.dim]

        norms = np.linalg.norm(mat, axis=1, keepdims=True)
        norms = np.where(norms < 1e-8, 1.0, norms)
        return (mat / norms).astype(np.float32)
