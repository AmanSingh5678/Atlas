import uuid

from fastapi import APIRouter, HTTPException, status

router = APIRouter()


@router.post("/upload")
async def upload_document() -> None:
    raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail="Document upload scheduled for Phase 1.")


@router.get("/sources")
async def list_sources() -> None:
    raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail="Source listing scheduled for Phase 1.")


@router.get("/sources/{source_id}")
async def get_source(source_id: uuid.UUID) -> None:
    raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail="Source inspection scheduled for Phase 1.")


@router.delete("/sources/{source_id}")
async def delete_source(source_id: uuid.UUID) -> None:
    raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail="Source deletion scheduled for Phase 1.")
