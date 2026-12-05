from datetime import datetime
from typing import Optional
import uuid

from pydantic import BaseModel, ConfigDict, Field

from app.models.chat import MessageRole


class ChatRequest(BaseModel):
    project_id: uuid.UUID
    session_id: Optional[uuid.UUID] = None
    query: str = Field(min_length=1, max_length=4000)


class CitationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    chunk_id: uuid.UUID
    relevance_score: float
    filename: Optional[str] = None
    start_line: Optional[int] = None
    end_line: Optional[int] = None
    page_number: Optional[int] = None
    excerpt: Optional[str] = None


class MessageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    session_id: uuid.UUID
    role: MessageRole
    content: str
    token_count: int
    latency_ms: Optional[int] = None
    created_at: datetime
    citations: list[CitationRead] = []


class ChatSessionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    user_id: uuid.UUID
    title: str
    created_at: datetime
    updated_at: datetime
