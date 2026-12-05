from app.core.celery_app import celery_app


@celery_app.task(name="app.workers.tasks_embeddings.reembed_chunks")
def reembed_chunks(source_id: str) -> dict[str, str]:
    """Phase 1: Recompute embeddings for existing chunks on model change or retry."""
    raise NotImplementedError("reembed_chunks will be implemented in Phase 1.")
