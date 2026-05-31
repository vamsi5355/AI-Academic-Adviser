from __future__ import annotations

import json
from functools import lru_cache
from typing import Any

from academic_advisor.database import get_database_manager
from academic_advisor.memory_schemas import Conversation, MemoryReadRequest, MemoryRetrieveRequest, MemoryWriteRequest, Milestone, UserPreferences
from academic_advisor.vector_store import get_vector_store_manager


class MemoryService:
    def __init__(self) -> None:
        self.database = get_database_manager()
        self.vector_store = get_vector_store_manager()

    def write_memory(self, memory_type: str, data: dict[str, Any]) -> dict[str, Any]:
        if memory_type == "conversation":
            memory = Conversation.model_validate(data)
            memory_id = self.database.write_conversation(memory)
            self.vector_store.upsert_memory(
                memory_id,
                memory.content,
                {"memory_type": memory_type, "user_id": memory.user_id, "turn_id": memory.turn_id, "role": memory.role},
            )
            return {"status": "success", "memory_id": memory_id}

        if memory_type == "preference":
            memory = UserPreferences.model_validate(data)
            memory_id = self.database.write_preferences(memory)
            self.vector_store.upsert_memory(
                memory_id,
                json.dumps(memory.preferences, sort_keys=True),
                {"memory_type": memory_type, "user_id": memory.user_id},
            )
            return {"status": "success", "memory_id": memory_id}

        if memory_type == "milestone":
            memory = Milestone.model_validate(data)
            memory_id = self.database.write_milestone(memory)
            self.vector_store.upsert_memory(
                memory_id,
                memory.description,
                {"memory_type": memory_type, "user_id": memory.user_id, "milestone_id": memory.milestone_id, "status": memory.status},
            )
            return {"status": "success", "memory_id": memory_id}

        raise ValueError(f"Unsupported memory type: {memory_type}")

    def read_memory(self, user_id: str, query_type: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        params = params or {}
        if query_type == "last_n_turns":
            limit = int(params.get("n", 5))
            results = [item.model_dump(mode="json") for item in self.database.get_last_turns(user_id, limit)]
            return {"results": results}

        if query_type == "preferences":
            result = self.database.get_preferences(user_id)
            return {"results": [] if result is None else [result.model_dump(mode="json")]}

        if query_type == "milestones":
            results = [item.model_dump(mode="json") for item in self.database.get_milestones(user_id)]
            return {"results": results}

        raise ValueError(f"Unsupported query_type: {query_type}")

    def retrieve_by_context(self, user_id: str, query_text: str, top_k: int = 3) -> dict[str, Any]:
        results = self.vector_store.query(user_id=user_id, query_text=query_text, top_k=top_k)
        return {"results": results}

    def tool_list(self) -> list[dict[str, str]]:
        return [
            {"name": "memory_write", "description": "Validate and persist conversation, preference, or milestone memories."},
            {"name": "memory_read", "description": "Retrieve structured memories from SQLite by user and query type."},
            {"name": "memory_retrieve_by_context", "description": "Retrieve semantically related memories from ChromaDB."},
        ]


@lru_cache(maxsize=1)
def get_memory_service() -> MemoryService:
    return MemoryService()
