"""
Pydantic models shared between routes.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Agent registry types
# ---------------------------------------------------------------------------

class AgentStream(BaseModel):
    mandatory: List[str] = []
    optional: List[str] = []


class AgentEntry(BaseModel):
    id: str
    name: str
    description: str = ""
    capabilities: List[str] = []
    input_data_streams: AgentStream = Field(default_factory=AgentStream)
    output_data_streams: AgentStream = Field(default_factory=AgentStream)


# ---------------------------------------------------------------------------
# Orchestrate endpoint
# ---------------------------------------------------------------------------

class OrchestrateRequest(BaseModel):
    task: str
    agents: List[AgentEntry] = []


class PlanTriple(BaseModel):
    # "from" is a Python reserved word, so we alias it.
    from_agent: str = Field(..., alias="from")
    op: str
    to_agent: str = Field(..., alias="to")

    model_config = {"populate_by_name": True}

    def to_dict(self) -> Dict[str, str]:
        return {"from": self.from_agent, "op": self.op, "to": self.to_agent}


class OrchestrateResponse(BaseModel):
    triples: List[Dict[str, str]]
    raw_output: str


# ---------------------------------------------------------------------------
# Run endpoint
# ---------------------------------------------------------------------------

class BlockSpec(BaseModel):
    id: str
    name: str
    agentId: Optional[str] = None


class RunRequest(BaseModel):
    """
    The frontend sends the current workflow as a flat list of triples
    plus optional block metadata so the runner can display agent names.
    """
    triples: List[Dict[str, str]]
    blocks: Optional[List[BlockSpec]] = None
