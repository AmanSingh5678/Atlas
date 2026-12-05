from collections import defaultdict
from dataclasses import dataclass
import uuid


@dataclass
class RetrievedChunk:
    chunk_id: uuid.UUID
    document_id: uuid.UUID
    content: str
    score: float
    start_line: int | None = None
    end_line: int | None = None
    page_number: int | None = None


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


async def hybrid_search(
    project_id: uuid.UUID,
    query: str,
    *,
    top_k: int = 10,
) -> list[RetrievedChunk]:
    """Phase 1: Vector similarity + PostgreSQL full-text search fused with RRF."""
    raise NotImplementedError("hybrid_search will be implemented in Phase 1.")
