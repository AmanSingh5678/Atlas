from datetime import datetime
from typing import Any, Optional
import uuid

from pydantic import BaseModel, ConfigDict

from app.models.source import IndexStatus, SourceType


class SourceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    name: str
    source_type: SourceType
    status: IndexStatus
    error_message: Optional[str] = None
    metadata_json: Optional[dict[str, Any]] = None
    created_at: datetime


class DocumentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    source_id: uuid.UUID
    filename: str
    mime_type: str
    file_size: int
    storage_key: Optional[str] = None
    created_at: datetime


class SourceWithDocumentsRead(SourceRead):
    documents: list[DocumentRead] = []
    chunk_count: int = 0
