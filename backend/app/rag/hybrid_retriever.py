"""Hybrid retriever combining PostgreSQL pgvector cosine search, Okapi BM25, RRF, and MMR."""

from __future__ import annotations

import logging
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import numpy as np
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db.models import KnowledgeChunk
from app.db.session import db_manager
from app.rag.bm25 import OkapiBM25Index
from app.rag.chunker import ChunkRecord, chunk_markdown_document, load_corpus_directory
from app.rag.embeddings import DenseEmbedder

log = logging.getLogger("camelcase.rag")


@dataclass(slots=True)
class RetrievedHit:
    """Single retrieved chunk with full dense, lexical, and RRF rank provenance."""

    chunk_id: str
    citation_index: int
    doc_slug: str
    topic: str
    category: str
    section_title: str
    content: str
    dense_score: float
    dense_rank: int
    bm25_score: float
    bm25_rank: int
    rrf_score: float
    rank_delta_vs_dense: int

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class HybridRetriever:
    """Manages corpus indexing into PostgreSQL/SQLite and executes RRF + MMR hybrid search."""

    def __init__(self, corpus_dir: Path | None = None) -> None:
        settings = get_settings()
        self.corpus_dir = corpus_dir or (Path(__file__).resolve().parent / "corpus")
        self.embedder = DenseEmbedder(dim=settings.embedding_dim)
        self.bm25 = OkapiBM25Index(k1=1.5, b=0.75)
        self._chunks_by_id: dict[str, ChunkRecord] = {}
        self._vectors_by_id: dict[str, np.ndarray] = {}
        self.is_ready = False

    async def bootstrap(self, db: AsyncSession, force_reindex: bool = False) -> int:
        """Load Markdown corpus, compute embeddings, sync with database, and build BM25 index."""
        file_chunks = load_corpus_directory(self.corpus_dir)
        if not file_chunks:
            log.warning("No Markdown files found in %s", self.corpus_dir)
            self.is_ready = True
            return 0

        existing_rows = (await db.execute(select(KnowledgeChunk))).scalars().all()
        custom_rows = [r for r in existing_rows if r.doc_slug.startswith("custom-")]

        all_records: list[ChunkRecord] = list(file_chunks)
        for row in custom_rows:
            all_records.append(
                ChunkRecord(
                    id=row.id,
                    doc_slug=row.doc_slug,
                    topic=row.topic,
                    category=row.category,
                    section_title=row.section_title,
                    content=row.content,
                    char_start=row.char_start,
                    char_end=row.char_end,
                    metadata=row.metadata_json or {},
                )
            )

        texts = [c.content for c in all_records]
        vectors = self.embedder.fit_transform(texts)

        self._chunks_by_id = {c.id: c for c in all_records}
        self._vectors_by_id = {
            all_records[i].id: vectors[i] for i in range(len(all_records))
        }
        self.bm25.fit([c.id for c in all_records], texts)

        if force_reindex or len(existing_rows) != len(all_records):
            await db.execute(delete(KnowledgeChunk))
            for idx, rec in enumerate(all_records):
                db.add(
                    KnowledgeChunk(
                        id=rec.id,
                        doc_slug=rec.doc_slug,
                        topic=rec.topic,
                        category=rec.category,
                        section_title=rec.section_title,
                        content=rec.content,
                        char_start=rec.char_start,
                        char_end=rec.char_end,
                        embedding=vectors[idx].tolist(),
                        metadata_json=rec.metadata,
                    )
                )
            await db.commit()

        self.is_ready = True
        log.info(
            "Hybrid index ready | chunks=%d pgvector=%s",
            len(all_records),
            db_manager.pgvector_enabled,
        )
        return len(all_records)

    async def ingest_custom_markdown(
        self,
        db: AsyncSession,
        title: str,
        markdown_text: str,
        category: str = "Custom Notes",
    ) -> list[str]:
        """Chunk, embed, and persist user-supplied Markdown notes into the hybrid index."""
        slug_clean = "".join(ch if ch.isalnum() else "-" for ch in title.lower()).strip("-")
        doc_slug = f"custom-{slug_clean[:48] or 'note'}"
        wrapped = (
            f"---\ntopic: {title.strip()}\ncategory: {category.strip()}\n---\n\n{markdown_text}"
        )
        new_chunks = chunk_markdown_document(wrapped, doc_slug=doc_slug)
        if not new_chunks:
            return []

        vecs = self.embedder.encode([c.content for c in new_chunks])
        await db.execute(delete(KnowledgeChunk).where(KnowledgeChunk.doc_slug == doc_slug))
        for idx, rec in enumerate(new_chunks):
            db.add(
                KnowledgeChunk(
                    id=rec.id,
                    doc_slug=rec.doc_slug,
                    topic=rec.topic,
                    category=rec.category,
                    section_title=rec.section_title,
                    content=rec.content,
                    char_start=rec.char_start,
                    char_end=rec.char_end,
                    embedding=vecs[idx].tolist(),
                    metadata_json=rec.metadata,
                )
            )
            self._chunks_by_id[rec.id] = rec
            self._vectors_by_id[rec.id] = vecs[idx]

        await db.commit()
        all_ids = list(self._chunks_by_id.keys())
        self.bm25.fit(all_ids, [self._chunks_by_id[cid].content for cid in all_ids])
        return [c.id for c in new_chunks]

    async def _dense_scores(self, db: AsyncSession, query_vec: np.ndarray) -> list[tuple[str, float]]:
        """Query pgvector cosine distance natively on PostgreSQL, or numpy dot product on SQLite."""
        if db_manager.pgvector_enabled:
            dist_expr = KnowledgeChunk.embedding.cosine_distance(query_vec.tolist())
            stmt = select(KnowledgeChunk.id, dist_expr.label("dist")).order_by(dist_expr)
            rows = (await db.execute(stmt)).all()
            if rows:
                return [(str(r.id), float(max(0.0, 1.0 - float(r.dist)))) for r in rows]

        scored = [
            (cid, float(np.dot(vec, query_vec)))
            for cid, vec in self._vectors_by_id.items()
        ]
        scored.sort(key=lambda pair: (-pair[1], pair[0]))
        return scored

    async def search(
        self,
        db: AsyncSession,
        query: str,
        top_k: int = 4,
        rrf_k: int = 60,
        dense_weight: float = 0.5,
        mmr_lambda: float = 0.78,
    ) -> dict[str, Any]:
        """Run Dense, Okapi BM25, and Reciprocal Rank Fusion + MMR diversity selection."""
        if not self.is_ready or not self._chunks_by_id:
            await self.bootstrap(db)
        if not self._chunks_by_id:
            return {"hybrid": [], "dense_only": [], "bm25_only": [], "backend": db_manager.active_dialect}

        q_vec = self.embedder.encode([query])[0]
        dense_ranked = await self._dense_scores(db, q_vec)
        bm25_ranked = self.bm25.score_all(query)

        dense_rank_map = {cid: idx + 1 for idx, (cid, _) in enumerate(dense_ranked)}
        dense_score_map = dict(dense_ranked)
        bm25_rank_map = {cid: idx + 1 for idx, (cid, _) in enumerate(bm25_ranked)}
        bm25_score_map = dict(bm25_ranked)

        bm25_weight = 1.0 - dense_weight
        rrf_scores: dict[str, float] = {}
        for cid in self._chunks_by_id:
            d_rank = dense_rank_map.get(cid, len(self._chunks_by_id) + 1)
            b_rank = bm25_rank_map.get(cid, len(self._chunks_by_id) + 1)
            # Only reward BM25 rank if at least one lexical token matched; else rely on dense + tail rank
            b_contrib = (
                bm25_weight * (1.0 / (rrf_k + b_rank))
                if bm25_score_map.get(cid, 0.0) > 0.0
                else bm25_weight * (1.0 / (rrf_k + len(self._chunks_by_id)))
            )
            rrf_scores[cid] = dense_weight * (1.0 / (rrf_k + d_rank)) + b_contrib

        rrf_sorted = sorted(rrf_scores.items(), key=lambda pair: (-pair[1], pair[0]))
        candidate_pool = [cid for cid, _ in rrf_sorted[: max(top_k * 3, 12)]]

        selected_ids = self._mmr_select(
            candidate_ids=candidate_pool,
            relevance_map=rrf_scores,
            top_k=top_k,
            mmr_lambda=mmr_lambda,
        )

        def build_hit(cid: str, rank_idx: int) -> RetrievedHit:
            rec = self._chunks_by_id[cid]
            d_r = dense_rank_map.get(cid, 999)
            return RetrievedHit(
                chunk_id=cid,
                citation_index=rank_idx,
                doc_slug=rec.doc_slug,
                topic=rec.topic,
                category=rec.category,
                section_title=rec.section_title,
                content=rec.content,
                dense_score=round(dense_score_map.get(cid, 0.0), 4),
                dense_rank=d_r,
                bm25_score=round(bm25_score_map.get(cid, 0.0), 4),
                bm25_rank=bm25_rank_map.get(cid, 999),
                rrf_score=round(rrf_scores.get(cid, 0.0), 5),
                rank_delta_vs_dense=d_r - rank_idx,
            )

        hybrid_hits = [build_hit(cid, idx + 1).to_dict() for idx, cid in enumerate(selected_ids)]
        dense_hits = [
            build_hit(cid, idx + 1).to_dict()
            for idx, (cid, _) in enumerate(dense_ranked[:top_k])
        ]
        bm25_hits = [
            build_hit(cid, idx + 1).to_dict()
            for idx, (cid, _) in enumerate(bm25_ranked[:top_k])
        ]

        return {
            "query": query,
            "backend": "postgresql+pgvector" if db_manager.pgvector_enabled else "sqlite+numpy",
            "total_indexed_chunks": len(self._chunks_by_id),
            "hybrid": hybrid_hits,
            "dense_only": dense_hits,
            "bm25_only": bm25_hits,
        }

    def _mmr_select(
        self,
        candidate_ids: list[str],
        relevance_map: dict[str, float],
        top_k: int,
        mmr_lambda: float,
    ) -> list[str]:
        """Maximal Marginal Relevance reranking to balance relevance and section diversity."""
        if not candidate_ids:
            return []
        max_rel = max(relevance_map[cid] for cid in candidate_ids) or 1.0
        selected: list[str] = []
        remaining = list(candidate_ids)

        while remaining and len(selected) < top_k:
            best_cid = remaining[0]
            best_val = -1e9
            for cid in remaining:
                norm_rel = relevance_map[cid] / max_rel
                if not selected:
                    sim_penalty = 0.0
                else:
                    vec = self._vectors_by_id[cid]
                    sim_penalty = max(
                        float(np.dot(vec, self._vectors_by_id[sel_id])) for sel_id in selected
                    )
                mmr_val = mmr_lambda * norm_rel - (1.0 - mmr_lambda) * sim_penalty
                if mmr_val > best_val:
                    best_val = mmr_val
                    best_cid = cid
            selected.append(best_cid)
            remaining.remove(best_cid)
        return selected


hybrid_retriever = HybridRetriever()
