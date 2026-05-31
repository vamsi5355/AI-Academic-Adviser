from __future__ import annotations

from dataclasses import dataclass
from typing import Awaitable, Callable

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


@dataclass
class MemorySnippet:
    content: str
    score: float
    metadata: dict[str, object]


class AcademicAdvisorAgent:
    def __init__(self, server_url: str = "http://localhost:8000/mcp") -> None:
        self.server_url = server_url

    async def _session(self) -> ClientSession:
        raise RuntimeError("Use the async context methods instead")

    async def retrieve_context(self, user_id: str, query_text: str, top_k: int = 3) -> list[MemorySnippet]:
        async with streamable_http_client(self.server_url) as (read_stream, write_stream, _):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                result = await session.call_tool(
                    "memory_retrieve_by_context",
                    {"user_id": user_id, "query_text": query_text, "top_k": top_k},
                )
                payload = result.structuredContent or {}
                snippets: list[MemorySnippet] = []
                for item in payload.get("results", []):
                    snippets.append(
                        MemorySnippet(
                            content=str(item.get("content", "")),
                            score=float(item.get("score", 0.0)),
                            metadata=dict(item.get("metadata", {})),
                        )
                    )
                return snippets

    async def remember_turn(self, memory_type: str, data: dict[str, object]) -> dict[str, object]:
        async with streamable_http_client(self.server_url) as (read_stream, write_stream, _):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                result = await session.call_tool("memory_write", {"memory_type": memory_type, "data": data})
                return dict(result.structuredContent or {})

    async def answer_with_memory(
        self,
        user_id: str,
        user_message: str,
        llm_callable: Callable[[str], Awaitable[str]] | None = None,
    ) -> str:
        snippets = await self.retrieve_context(user_id=user_id, query_text=user_message, top_k=3)
        memory_context = "\n".join(f"- {snippet.content}" for snippet in snippets)
        prompt = (
            "You are an academic advisor. Use the retrieved memory below to answer helpfully.\n\n"
            f"Memory:\n{memory_context or '- No relevant long-term memory found.'}\n\n"
            f"Student: {user_message}"
        )
        if llm_callable is not None:
            return await llm_callable(prompt)
        return prompt
