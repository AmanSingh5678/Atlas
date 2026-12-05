import uuid

from fastapi import APIRouter, HTTPException, status

router = APIRouter()


@router.post("/cases")
async def create_eval_case() -> None:
    raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail="Evaluation harness scheduled for Phase 5.")


@router.post("/runs")
async def start_eval_run() -> None:
    raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail="Evaluation harness scheduled for Phase 5.")


@router.get("/runs/{run_id}")
async def get_eval_run(run_id: uuid.UUID) -> None:
    raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail="Evaluation harness scheduled for Phase 5.")
