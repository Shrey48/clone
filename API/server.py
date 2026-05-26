"""
SAMVIT FastAPI server.

Start with:
    cd /path/to/SAMVIT
    uvicorn API.server:app --reload --port 8000

Endpoints:
    GET  /api/health          – liveness check
    GET  /api/registry        – agent registry JSON
    POST /api/orchestrate     – LLM → plan triples
    POST /api/run             – execute workflow, stream SSE events
"""

from __future__ import annotations

import json
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from .models import OrchestrateRequest, OrchestrateResponse, RunRequest
from .orchestrate import orchestrate as _orchestrate
from .runner import execute_workflow

# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------

app = FastAPI(
    title="SAMVIT API",
    description="Backend API connecting the C3AN workflow frontend to the Python engine.",
    version="0.1.0",
)

# Allow the Vite dev server (and its production preview) to call us.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",   # Vite dev
        "http://localhost:4173",   # Vite preview
        "http://127.0.0.1:5173",
        "http://127.0.0.1:4173",
    ],
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Registry path (relative to project root, not this file)
# ---------------------------------------------------------------------------

_REGISTRY_PATH = Path(__file__).parent.parent / "Code" / "Agents" / "Registries" / "agent_registry.json"


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.get("/api/health")
async def health() -> dict:
    return {"status": "ok"}


@app.get("/api/registry")
async def get_registry() -> dict:
    """Return the agent registry JSON used by the orchestrator."""
    if not _REGISTRY_PATH.exists():
        raise HTTPException(status_code=404, detail=f"Registry not found at {_REGISTRY_PATH}")
    return json.loads(_REGISTRY_PATH.read_text(encoding="utf-8"))


@app.post("/api/orchestrate", response_model=OrchestrateResponse)
async def orchestrate(request: OrchestrateRequest) -> OrchestrateResponse:
    """
    Run Granite LLM inference to generate workflow triples from a task description.

    The model is loaded lazily on the first call (~20–40 s on CPU, faster on MPS).
    Subsequent calls reuse the in-memory model.
    """
    if not request.task.strip():
        raise HTTPException(status_code=422, detail="task must not be empty")

    result = await _orchestrate(
        task=request.task,
        agents=[a.model_dump() for a in request.agents],
    )

    return OrchestrateResponse(
        triples=result["triples"],
        raw_output=result["raw_output"],
    )


@app.post("/api/run")
async def run_workflow(request: RunRequest) -> StreamingResponse:
    """
    Execute the workflow described by triples, streaming SSE events back.

    Each agent step emits:
      step_start → step_complete | step_error

    The stream ends with pipeline_complete.
    """
    if not request.triples:
        raise HTTPException(status_code=422, detail="triples must not be empty")

    blocks_dicts = (
        [b.model_dump() for b in request.blocks] if request.blocks else None
    )

    async def event_stream():
        async for chunk in execute_workflow(request.triples, blocks_dicts):
            yield chunk

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",   # disable nginx buffering if proxied
        },
    )
