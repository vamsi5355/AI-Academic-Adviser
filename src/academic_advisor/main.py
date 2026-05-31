from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any

from fastapi import Body, FastAPI, HTTPException
from fastapi.responses import JSONResponse

from academic_advisor.config import get_settings
from academic_advisor.mcp_server import mcp
from academic_advisor.memory_service import get_memory_service
from academic_advisor.memory_schemas import MemoryReadRequest, MemoryRetrieveRequest, MemoryWriteRequest

TOOL_METADATA = get_memory_service().tool_list()


@asynccontextmanager
async def lifespan(app: FastAPI):
    get_memory_service()
    async with mcp.session_manager.run():
        yield


app = FastAPI(title="AI Academic Advisor", version="1.0.0", lifespan=lifespan)
app.mount("/mcp", mcp.streamable_http_app())


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/tools")
def tools() -> dict[str, list[dict[str, str]]]:
    return {"tools": TOOL_METADATA}


@app.post("/invoke/{tool_name}")
def invoke_tool(tool_name: str, payload: dict[str, Any] = Body(...)):
    service = get_memory_service()
    if tool_name == "memory_write":
        try:
            validated = MemoryWriteRequest.model_validate(payload)
            result = service.write_memory(validated.memory_type, validated.data)
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return JSONResponse(status_code=201, content=result)

    if tool_name == "memory_read":
        try:
            validated = MemoryReadRequest.model_validate(payload)
            return service.read_memory(validated.user_id, validated.query_type, validated.params)
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    if tool_name == "memory_retrieve_by_context":
        try:
            validated = MemoryRetrieveRequest.model_validate(payload)
            return service.retrieve_by_context(validated.user_id, validated.query_text, validated.top_k)
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    raise HTTPException(status_code=404, detail=f"Unknown tool: {tool_name}")


if __name__ == "__main__":
    import uvicorn

    settings = get_settings()
    uvicorn.run("academic_advisor.main:app", host=settings.mcp_host, port=settings.mcp_port, reload=False)
