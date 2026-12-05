from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_project_with_role
from app.core.database import get_db
from app.models.user import Role, User
from app.schemas.search import SearchHitRead, SearchRequest, SearchResponse
from app.services.retrieval_service import hybrid_search

router = APIRouter()


@router.post("", response_model=SearchResponse)
async def run_hybrid_search(
    payload: SearchRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SearchResponse:
    await get_project_with_role(
        db,
        project_id=payload.project_id,
        user_id=current_user.id,
        min_role=Role.VIEWER,
    )
    hits = await hybrid_search(
        db,
        project_id=payload.project_id,
        query=payload.query,
        top_k=payload.top_k,
    )
    return SearchResponse(
        query=payload.query,
        results=[
            SearchHitRead(
                chunk_id=h.chunk_id,
                document_id=h.document_id,
                source_id=h.source_id,
                filename=h.filename,
                content=h.content,
                score=h.score,
                start_line=h.start_line,
                end_line=h.end_line,
                page_number=h.page_number,
            )
            for h in hits
        ],
    )
