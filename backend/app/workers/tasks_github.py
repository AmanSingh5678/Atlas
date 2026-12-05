from app.core.celery_app import celery_app


@celery_app.task(name="app.workers.tasks_github.sync_repository")
def sync_repository(source_id: str) -> dict[str, str]:
    """Phase 2: Clone/diff GitHub repository and dispatch per-file ingestion."""
    raise NotImplementedError("sync_repository will be implemented in Phase 2.")
