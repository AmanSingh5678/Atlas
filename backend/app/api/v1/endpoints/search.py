from fastapi import APIRouter, HTTPException, status

router = APIRouter()


@router.post("")
async def hybrid_search() -> None:
    raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail="Hybrid search scheduled for Phase 1.")


@router.get("/symbols")
async def search_symbols() -> None:
    raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail="Symbol search scheduled for Phase 2.")
