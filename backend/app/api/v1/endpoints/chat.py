import uuid

from fastapi import APIRouter, HTTPException, status

router = APIRouter()


@router.post("")
async def chat_stream() -> None:
    raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail="Streaming RAG chat scheduled for Phase 1.")


@router.get("/sessions")
async def list_sessions() -> None:
    raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail="Chat sessions scheduled for Phase 1.")


@router.get("/sessions/{session_id}/messages")
async def list_session_messages(session_id: uuid.UUID) -> None:
    raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail="Chat message history scheduled for Phase 1.")
