from app.core.celery_app import celery_app


@celery_app.task(name="app.workers.tasks_documents.process_document")
def process_document(document_id: str) -> dict[str, str]:
    """Phase 1: Parse uploaded document -> chunk -> embed -> bulk insert Chunks."""
    raise NotImplementedError("process_document will be implemented in Phase 1.")
