import uuid

from sqlalchemy import delete

from app.core.celery_app import celery_app
from app.core.database import get_sync_session_factory
from app.core.logging import get_logger
from app.models.chunk import Chunk
from app.models.document import Document
from app.models.source import IndexStatus, Source
from app.services.chunking_service import chunk_sections
from app.services.document_parser_service import parse_document_bytes
from app.services.embedding_service import embed_texts_sync
from app.services.storage_service import get_storage_service

logger = get_logger("atlas.workers.documents")


@celery_app.task(name="app.workers.tasks_documents.process_document")
def process_document(document_id: str) -> dict[str, object]:
    """
    Ingestion pipeline for an uploaded document:
    1. Download bytes from MinIO/S3
    2. Parse text + page/sheet metadata
    3. Chunk prose with token/line provenance
    4. Embed chunks via Google Gemini
    5. Persist Chunk rows and update Source status
    """
    session_factory = get_sync_session_factory()
    doc_uuid = uuid.UUID(document_id)

    with session_factory() as db:
        document = db.get(Document, doc_uuid)
        if document is None:
            raise ValueError(f"Document {document_id} not found.")

        source = db.get(Source, document.source_id)
        if source is None:
            raise ValueError(f"Source {document.source_id} not found.")

        source.status = IndexStatus.PROCESSING
        source.error_message = None
        db.commit()

        try:
            if not document.storage_key:
                raise ValueError("Document storage_key is missing.")

            raw_bytes = get_storage_service().download_bytes(document.storage_key)
            sections = parse_document_bytes(
                raw_bytes,
                filename=document.filename,
                mime_type=document.mime_type,
            )
            text_chunks = chunk_sections(sections)
            if not text_chunks:
                raise ValueError("No extractable text found in document.")

            vectors = embed_texts_sync([chunk.content for chunk in text_chunks])

            # Replace any prior chunks on retry for idempotency
            db.execute(delete(Chunk).where(Chunk.document_id == document.id))

            chunk_rows = [
                Chunk(
                    document_id=document.id,
                    chunk_index=idx,
                    content=chunk.content,
                    token_count=chunk.token_count,
                    start_line=chunk.start_line,
                    end_line=chunk.end_line,
                    page_number=chunk.page_number,
                    metadata_json=chunk.metadata,
                    embedding=vector,
                )
                for idx, (chunk, vector) in enumerate(zip(text_chunks, vectors))
            ]
            db.add_all(chunk_rows)
            source.status = IndexStatus.READY
            source.error_message = None
            db.commit()

            logger.info(
                "document_processed",
                document_id=document_id,
                source_id=str(source.id),
                chunk_count=len(chunk_rows),
            )
            return {
                "document_id": document_id,
                "source_id": str(source.id),
                "chunk_count": len(chunk_rows),
                "status": IndexStatus.READY.value,
            }
        except Exception as exc:
            db.rollback()
            failed_source = db.get(Source, document.source_id)
            if failed_source is not None:
                failed_source.status = IndexStatus.FAILED
                failed_source.error_message = str(exc)[:2000]
                db.commit()
            logger.exception("document_processing_failed", document_id=document_id, error=str(exc))
            raise
