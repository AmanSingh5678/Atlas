import uuid

from fastapi import APIRouter, HTTPException, status

router = APIRouter()


@router.get("/runs")
async def list_agent_runs() -> None:
    raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail="Agent inspection scheduled for Phase 3.")


@router.get("/runs/{run_id}")
async def get_agent_run(run_id: uuid.UUID) -> None:
    raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail="Agent inspection scheduled for Phase 3.")
