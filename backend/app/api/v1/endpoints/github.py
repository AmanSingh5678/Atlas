import uuid

from fastapi import APIRouter, HTTPException, status

router = APIRouter()


@router.get("/repos")
async def list_repos() -> None:
    raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail="GitHub integration scheduled for Phase 2.")


@router.post("/repos/connect")
async def connect_repo() -> None:
    raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail="GitHub integration scheduled for Phase 2.")


@router.post("/repos/{repo_id}/resync")
async def resync_repo(repo_id: uuid.UUID) -> None:
    raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail="GitHub integration scheduled for Phase 2.")
