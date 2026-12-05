from collections import defaultdict
from dataclasses import dataclass
import math
import re
from typing import Optional
import uuid

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.chunk import Chunk
from app.models.document import Document
from app.models.source import IndexStatus, Source
from app.services.embedding_service import embed_query


@dataclass
class RetrievedChunk:
    chunk_id: uuid.UUID
    document_id: uuid.UUID
    source_id: uuid.UUID
    filename: str
    content: str
    score: float
    start_line: Optional[int] = None
    end_line: Optional[int] = None
    page_number: Optional[int] = None


def reciprocal_rank_fusion(
    ranked_lists: list[list[uuid.UUID]],
    *,
    k: int = 60,
) -> list[tuple[uuid.UUID, float]]:
    """Combine multiple ranked candidate lists using Reciprocal Rank Fusion (RRF)."""
    scores: dict[uuid.UUID, float] = defaultdict(float)
    for candidates in ranked_lists:
        for rank, chunk_id in enumerate(candidates, start=1):
            scores[chunk_id] += 1.0 / (k + rank)
    return sorted(scores.items(), key=lambda item: item[1], reverse=True)


def _cosine_similarity(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


def _tokenize_terms(value: str) -> set[str]:
    return {tok for tok in re.findall(r"[a-z0-9]+", value.lower()) if len(tok) > 1}


async def hybrid_search(
    db: AsyncSession,
    *,
    project_id: uuid.UUID,
    query: str,
    top_k: int = 8,
) -> list[RetrievedChunk]:
    """
    Hybrid retrieval combining pgvector cosine similarity and PostgreSQL full-text
    search fused via Reciprocal Rank Fusion (RRF).
    Includes an in-process fallback when running against SQLite test databases.
    """
    clean_query = query.strip()
    if not clean_query:
        return []

    query_vector = await embed_query(clean_query)
    candidate_limit = max(top_k * 3, 20)
    dialect_name = db.bind.dialect.name if db.bind is not None else "postgresql"

    if dialect_name == "postgresql":
        vector_literal = "[" + ",".join(f"{v:.8f}" for v in query_vector) + "]"

        vec_sql = text(
            """
            SELECT c.id
            FROM chunks c
            JOIN documents d ON c.document_id = d.id
            JOIN sources s ON d.source_id = s.id
            WHERE s.project_id = :project_id
              AND s.status = :ready_status
              AND c.embedding IS NOT NULL
            ORDER BY c.embedding <=> CAST(:qvec AS vector)
            LIMIT :limit
            """
        )
        vec_rows = (
            await db.execute(
                vec_sql,
                {
                    "project_id": project_id,
                    "ready_status": IndexStatus.READY.value,
                    "qvec": vector_literal,
                    "limit": candidate_limit,
                },
            )
        ).scalars().all()

        fts_sql = text(
            """
            SELECT c.id
            FROM chunks c
            JOIN documents d ON c.document_id = d.id
            JOIN sources s ON d.source_id = s.id
            WHERE s.project_id = :project_id
              AND s.status = :ready_status
              AND c.content_tsv @@ websearch_to_tsquery('english', :query)
            ORDER BY ts_rank_cd(c.content_tsv, websearch_to_tsquery('english', :query)) DESC
            LIMIT :limit
            """
        )
        fts_rows = (
            await db.execute(
                fts_sql,
                {
                    "project_id": project_id,
                    "ready_status": IndexStatus.READY.value,
                    "query": clean_query,
                    "limit": candidate_limit,
                },
            )
        ).scalars().all()

        vec_ids = [row if isinstance(row, uuid.UUID) else uuid.UUID(str(row)) for row in vec_rows]
        fts_ids = [row if isinstance(row, uuid.UUID) else uuid.UUID(str(row)) for row in fts_rows]
        fused = reciprocal_rank_fusion([vec_ids, fts_ids])[:top_k]
        if not fused:
            return []

        top_ids = [cid for cid, _ in fused]
        score_map = dict(fused)

        rows = (
            await db.execute(
                select(Chunk, Document)
                .join(Document, Chunk.document_id == Document.id)
                .where(Chunk.id.in_(top_ids))
            )
        ).all()
        by_id = {chunk.id: (chunk, doc) for chunk, doc in rows}

        results: list[RetrievedChunk] = []
        for chunk_id in top_ids:
            if chunk_id not in by_id:
                continue
            chunk, doc = by_id[chunk_id]
            results.append(
                RetrievedChunk(
                    chunk_id=chunk.id,
                    document_id=doc.id,
                    source_id=doc.source_id,
                    filename=doc.filename,
                    content=chunk.content,
                    score=round(score_map[chunk_id], 6),
                    start_line=chunk.start_line,
                    end_line=chunk.end_line,
                    page_number=chunk.page_number,
                )
            )
        return results

    # SQLite fallback for isolated unit tests
    stmt = (
        select(Chunk, Document)
        .join(Document, Chunk.document_id == Document.id)
        .join(Source, Document.source_id == Source.id)
        .where(
            Source.project_id == project_id,
            Source.status == IndexStatus.READY,
        )
    )
    all_rows = (await db.execute(stmt)).all()
    if not all_rows:
        return []

    query_terms = _tokenize_terms(clean_query)
    vec_scored: list[tuple[uuid.UUID, float]] = []
    fts_scored: list[tuple[uuid.UUID, float]] = []
    by_id: dict[uuid.UUID, tuple[Chunk, Document]] = {}

    for chunk, doc in all_rows:
        by_id[chunk.id] = (chunk, doc)
        if chunk.embedding:
            vec_scored.append((chunk.id, _cosine_similarity(query_vector, list(chunk.embedding))))
        if query_terms:
            chunk_terms = _tokenize_terms(chunk.content)
            overlap = len(query_terms & chunk_terms)
            if overlap > 0:
                fts_scored.append((chunk.id, overlap / len(query_terms)))

    vec_ids = [cid for cid, _ in sorted(vec_scored, key=lambda x: x[1], reverse=True)[:candidate_limit]]
    fts_ids = [cid for cid, _ in sorted(fts_scored, key=lambda x: x[1], reverse=True)[:candidate_limit]]
    fused = reciprocal_rank_fusion([vec_ids, fts_ids])[:top_k]

    return [
        RetrievedChunk(
            chunk_id=cid,
            document_id=by_id[cid][1].id,
            source_id=by_id[cid][1].source_id,
            filename=by_id[cid][1].filename,
            content=by_id[cid][0].content,
            score=round(score, 6),
            start_line=by_id[cid][0].start_line,
            end_line=by_id[cid][0].end_line,
            page_number=by_id[cid][0].page_number,
        )
        for cid, score in fused
        if cid in by_id
    ]
