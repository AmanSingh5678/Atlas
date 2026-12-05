from fastapi import APIRouter, HTTPException, status

router = APIRouter()


@router.get("/usage")
async def get_usage() -> None:
    raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail="Analytics scheduled for Phase 4.")


@router.get("/latency")
async def get_latency() -> None:
    raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail="Analytics scheduled for Phase 4.")


@router.get("/top-queries")
async def get_top_queries() -> None:
    raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail="Analytics scheduled for Phase 4.")
