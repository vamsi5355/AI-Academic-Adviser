from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class Conversation(BaseModel):
    user_id: str
    turn_id: int
    role: str
    content: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class UserPreferences(BaseModel):
    user_id: str
    preferences: dict[str, Any]


class Milestone(BaseModel):
    user_id: str
    milestone_id: str
    description: str
    status: str
    date_achieved: datetime | None = None


class MemoryWriteRequest(BaseModel):
    memory_type: Literal["conversation", "milestone", "preference"]
    data: dict[str, Any]


class MemoryReadRequest(BaseModel):
    user_id: str
    query_type: str
    params: dict[str, Any] = Field(default_factory=dict)


class MemoryRetrieveRequest(BaseModel):
    user_id: str
    query_text: str
    top_k: int = 3
