from __future__ import annotations

from typing import Any

from mcp.server.fastmcp import FastMCP

from academic_advisor.memory_service import get_memory_service

mcp = FastMCP("AI Academic Advisor", json_response=True, stateless_http=True)
mcp.settings.streamable_http_path = "/"


@mcp.tool()
def memory_write(memory_type: str, data: dict[str, Any]) -> dict[str, Any]:
    """Persist a conversation, preference, or milestone memory."""
    return get_memory_service().write_memory(memory_type, data)


@mcp.tool()
def memory_read(user_id: str, query_type: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
    """Read structured memories for a user."""
    return get_memory_service().read_memory(user_id, query_type, params)


@mcp.tool()
def memory_retrieve_by_context(user_id: str, query_text: str, top_k: int = 3) -> dict[str, Any]:
    """Perform semantic search over long-term memory."""
    return get_memory_service().retrieve_by_context(user_id, query_text, top_k)
