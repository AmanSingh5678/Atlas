from typing import Optional
import uuid

from pydantic import BaseModel, Field


class SearchRequest(BaseModel):
    project_id: uuid.UUID
    query: str = Field(min_length=1, max_length=2000)
    top_k: int = Field(default=8, ge=1, le=30)


class SearchHitRead(BaseModel):
    chunk_id: uuid.UUID
    document_id: uuid.UUID
    source_id: uuid.UUID
    filename: str
    content: str
    score: float
    start_line: Optional[int] = None
    end_line: Optional[int] = None
    page_number: Optional[int] = None


class SearchResponse(BaseModel):
    query: str
    results: list[SearchHitRead]
