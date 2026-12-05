import uuid

from fastapi import APIRouter, HTTPException, status

router = APIRouter()


@router.get("/entities/{entity_id}")
async def get_entity(entity_id: uuid.UUID) -> None:
    raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail="Code intelligence scheduled for Phase 2.")


@router.get("/entities/{entity_id}/relationships")
async def get_entity_relationships(entity_id: uuid.UUID) -> None:
    raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail="Code intelligence scheduled for Phase 2.")


@router.get("/entities/{entity_id}/callers")
async def get_entity_callers(entity_id: uuid.UUID) -> None:
    raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail="Code intelligence scheduled for Phase 2.")
