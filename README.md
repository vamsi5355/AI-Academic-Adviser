# AI Academic Advisor

A compact, friendly guide to run and test the AI Academic Advisor service locally.

What this project does
- Small FastAPI service that stores structured conversation memory in SQLite and indexes text for semantic search using ChromaDB.
- Exposes three memory tools (available via HTTP and MCP):
  - `memory_write` — persist conversation, preference, or milestone data
  - `memory_read` — read structured memory for a user
  - `memory_retrieve_by_context` — semantic search (returns `content`, `metadata`, `score`)

Project layout
- `src/academic_advisor/` — main app, MCP surface, and memory service
- `src/sentence_transformers/__init__.py` — small local embedding shim (keeps Docker builds fast)
- `docker-compose.yml`, `.env.example`, `submission.json`, `docs/memory_architecture.svg`

Quick start (Docker)
1. Build and start the service (runs detached):

```bash
docker compose -f "d:/PROJECTS/AI Academic Advisor/docker-compose.yml" build
docker compose -f "d:/PROJECTS/AI Academic Advisor/docker-compose.yml" up -d
```

The API will be available at: http://localhost:8000

Check Health at http://localhost:8000/health

API endpoints
- `GET /health` — returns `{ "status": "ok" }`
- `GET /tools` — lists available tools
- `POST /invoke/memory_write` — write a memory
- `POST /invoke/memory_read` — read memories
- `POST /invoke/memory_retrieve_by_context` — semantic search

Quick examples

Health check

```bash
curl -sS http://localhost:8000/health
```

List tools

```bash
curl -sS http://localhost:8000/tools
```

Write a conversation (example)

```bash
curl -sS -X POST http://localhost:8000/invoke/memory_write \
  -H "Content-Type: application/json" \
  -d '{"memory_type":"conversation","data":{"user_id":"test_user_01","turn_id":1,"role":"user","content":"hello world"}}'
```

Read recent turns

```bash
curl -sS -X POST http://localhost:8000/invoke/memory_read \
  -H "Content-Type: application/json" \
  -d '{"user_id":"test_user_01","query_type":"last_n_turns","params":{"n":5}}'
```

Semantic retrieval

```bash
curl -sS -X POST http://localhost:8000/invoke/memory_retrieve_by_context \
  -H "Content-Type: application/json" \
  -d '{"user_id":"test_user_02","query_text":"What subjects does the student find interesting?","top_k":1}'
```

Data and persistence
- The service stores data in the `data/` folder (mounted into the container). After running you should see `advisor_memory.db` and a `chroma_db` directory.

Troubleshooting
- Validation errors: check `src/academic_advisor/memory_schemas.py` for required fields and shapes.
- Slow Docker builds: the local shim at `src/sentence_transformers/__init__.py` avoids heavy ML packages during image build.
- Docker on Windows: ensure Docker Desktop is running and set to Linux containers.

Where to look in the code
- `src/academic_advisor/main.py` — API and routes
- `src/academic_advisor/mcp_server.py` — MCP tool surface
- `src/academic_advisor/memory_service.py` — DB and vector store glue
- `src/academic_advisor/memory_schemas.py` — pydantic validation models
- `src/sentence_transformers/__init__.py` — local embedding shim

Advanced: quick verification steps
1. Start the stack (see Quick start).
2. Confirm health and tools:

```bash
curl -sS http://localhost:8000/health
curl -sS http://localhost:8000/tools
```

3. Write → Read → Retrieve (example flow):

```bash
curl -sS -X POST http://localhost:8000/invoke/memory_write \
  -H "Content-Type: application/json" \
  -d '{"memory_type":"conversation","data":{"user_id":"test_user_01","turn_id":1,"role":"user","content":"hello world"}}'

curl -sS -X POST http://localhost:8000/invoke/memory_read \
  -H "Content-Type: application/json" \
  -d '{"user_id":"test_user_01","query_type":"last_n_turns","params":{"n":5}}'

curl -sS -X POST http://localhost:8000/invoke/memory_retrieve_by_context \
  -H "Content-Type: application/json" \
  -d '{"user_id":"test_user_01","query_text":"hello","top_k":3}'
```

Where to find submission artifacts
- `docker-compose.yml`, `.env.example`, `submission.json`, `docs/memory_architecture.svg`

Notes
- Keep the local embedding shim if you removed heavy ML packages to keep Docker builds fast and reliable.


