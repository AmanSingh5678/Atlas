import uuid

from sqlalchemy import select

from app.core.celery_app import celery_app
from app.core.database import get_sync_session_factory
from app.models.chunk import Chunk
from app.models.document import Document
from app.models.source import IndexStatus, Source
from app.services.embedding_service import embed_texts_sync


@celery_app.task(name="app.workers.tasks_embeddings.reembed_chunks")
def reembed_chunks(source_id: str) -> dict[str, object]:
    """Recompute embeddings for all chunks belonging to a Source."""
    session_factory = get_sync_session_factory()
    source_uuid = uuid.UUID(source_id)

    with session_factory() as db:
        source = db.get(Source, source_uuid)
        if source is None:
            raise ValueError(f"Source {source_id} not found.")

        source.status = IndexStatus.PROCESSING
        source.error_message = None
        db.commit()

        try:
            stmt = (
                select(Chunk)
                .join(Document, Chunk.document_id == Document.id)
                .where(Document.source_id == source_uuid)
                .order_by(Chunk.chunk_index.asc())
            )
            chunks = list(db.scalars(stmt).all())
            if chunks:
                vectors = embed_texts_sync([c.content for c in chunks])
                for chunk, vec in zip(chunks, vectors):
                    chunk.embedding = vec

            source.status = IndexStatus.READY
            db.commit()
            return {"source_id": source_id, "reembedded": len(chunks)}
        except Exception as exc:
            db.rollback()
            failed_source = db.get(Source, source_uuid)
            if failed_source is not None:
                failed_source.status = IndexStatus.FAILED
                failed_source.error_message = str(exc)[:2000]
                db.commit()
            raise
