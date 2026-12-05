from datetime import datetime
from typing import Any, Optional
import uuid

from pydantic import BaseModel, ConfigDict

from app.models.agent import AgentRunStatus


class AgentStepRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    step_number: int
    tool_name: str
    tool_input: Optional[dict[str, Any]] = None
    tool_output: Optional[str] = None
    reasoning: Optional[str] = None
    created_at: datetime


class AgentRunRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    message_id: uuid.UUID
    project_id: uuid.UUID
    status: AgentRunStatus
    max_steps: int
    error_message: Optional[str] = None
    created_at: datetime
    steps: list[AgentStepRead] = []
