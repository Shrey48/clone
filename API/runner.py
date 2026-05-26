"""
Workflow runner: executes a seq/brn/agg graph and yields SSE-formatted events.

Topology is derived from the triples sent by the frontend.
Real agent implementations are called when registered; otherwise a stub runs.
"""

from __future__ import annotations

import asyncio
import json
import time
from collections import defaultdict, deque
from typing import Any, AsyncIterator, Callable, Dict, List, Optional, Set, Tuple


# ---------------------------------------------------------------------------
# Agent implementation registry
# ---------------------------------------------------------------------------
# Keys are agent IDs or names (lowercase).  Register real callables here
# when the Python agents are ready.  Stubs are used for anything unregistered.

AgentFn = Callable[[Dict[str, Any]], Dict[str, Any]]
_AGENT_REGISTRY: Dict[str, AgentFn] = {}


def register_agent(agent_id: str, fn: AgentFn) -> None:
    _AGENT_REGISTRY[agent_id.lower()] = fn


# ---------------------------------------------------------------------------
# Topology helpers
# ---------------------------------------------------------------------------

def _build_topology(
    triples: List[Dict[str, str]],
) -> Tuple[List[str], Dict[str, List[str]], Dict[str, List[str]], Dict[str, str]]:
    """
    Returns:
        topo_order  – nodes in execution order (topological sort)
        successors  – node → list of successor node ids
        predecessors – node → list of predecessor node ids
        edge_ops    – "from::to" → op ("seq" | "brn" | "agg")
    """
    nodes: Set[str] = set()
    successors: Dict[str, List[str]] = defaultdict(list)
    predecessors: Dict[str, List[str]] = defaultdict(list)
    edge_ops: Dict[str, str] = {}

    for triple in triples:
        frm = triple.get("from", "").strip()
        to = triple.get("to", "").strip()
        op = triple.get("op", "seq").strip()
        if not frm or not to:
            continue
        nodes.add(frm)
        nodes.add(to)
        if to not in successors[frm]:
            successors[frm].append(to)
        if frm not in predecessors[to]:
            predecessors[to].append(frm)
        edge_ops[f"{frm}::{to}"] = op

    # Kahn's algorithm for topological sort
    in_degree = {n: len(predecessors[n]) for n in nodes}
    queue: deque[str] = deque(n for n in nodes if in_degree[n] == 0)
    topo: List[str] = []

    while queue:
        node = queue.popleft()
        topo.append(node)
        for succ in successors[node]:
            in_degree[succ] -= 1
            if in_degree[succ] == 0:
                queue.append(succ)

    # If there's a cycle, append remaining nodes (best-effort)
    remaining = [n for n in nodes if n not in topo]
    topo.extend(remaining)

    return topo, dict(successors), dict(predecessors), edge_ops


# ---------------------------------------------------------------------------
# SSE helpers
# ---------------------------------------------------------------------------

def _sse(event: Dict[str, Any]) -> str:
    return f"data: {json.dumps(event)}\n\n"


# ---------------------------------------------------------------------------
# Stub agent (used when no real implementation is registered)
# ---------------------------------------------------------------------------

async def _stub_agent(
    agent_name: str,
    inputs: Dict[str, Any],
    delay: float = 0.6,
) -> Dict[str, Any]:
    await asyncio.sleep(delay)
    return {
        "agent": agent_name,
        "status": "ok",
        "note": "stub execution — register a real implementation via runner.register_agent()",
        "received_keys": list(inputs.keys()),
        "timestamp": time.time(),
    }


async def _call_agent(
    agent_id: str,
    agent_name: str,
    inputs: Dict[str, Any],
) -> Dict[str, Any]:
    fn = _AGENT_REGISTRY.get(agent_id.lower()) or _AGENT_REGISTRY.get(agent_name.lower())
    if fn is not None:
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, fn, inputs)
    return await _stub_agent(agent_name, inputs)


# ---------------------------------------------------------------------------
# Main streaming executor
# ---------------------------------------------------------------------------

async def execute_workflow(
    triples: List[Dict[str, str]],
    blocks: Optional[List[Dict[str, Any]]] = None,
) -> AsyncIterator[str]:
    """
    Yields SSE-formatted strings.

    Event types:
      pipeline_start   – emitted once at start
      step_start       – emitted before each agent runs
      step_complete    – emitted after each agent finishes
      step_error       – emitted if an agent raises
      pipeline_complete – emitted at the end
    """
    if not triples:
        yield _sse({"type": "error", "message": "No triples provided — nothing to execute."})
        return

    # Build a name → id lookup from block specs
    name_to_id: Dict[str, str] = {}
    if blocks:
        for b in blocks:
            name_to_id[b.get("name", "").lower()] = b.get("agentId") or b.get("id", "")

    topo, successors, predecessors, edge_ops = _build_topology(triples)

    yield _sse({
        "type": "pipeline_start",
        "total_steps": len(topo),
        "agents": topo,
    })

    # Accumulated outputs keyed by node id
    outputs: Dict[str, Any] = {}
    completed: Set[str] = set()
    errored: Set[str] = set()

    for step_idx, node in enumerate(topo):
        # Collect inputs from all predecessor outputs
        inputs: Dict[str, Any] = {}
        for pred in predecessors.get(node, []):
            op = edge_ops.get(f"{pred}::{node}", "seq")
            if pred in outputs:
                inputs[pred] = outputs[pred]

        agent_id = name_to_id.get(node.lower(), node)

        yield _sse({
            "type": "step_start",
            "step": step_idx + 1,
            "agent": node,
            "agent_id": agent_id,
            "op": edge_ops.get(f"{list(predecessors.get(node, [None]))[0]}::{node}", "seq")
            if predecessors.get(node)
            else "entry",
        })

        try:
            result = await _call_agent(agent_id, node, inputs)
            outputs[node] = result
            completed.add(node)

            yield _sse({
                "type": "step_complete",
                "step": step_idx + 1,
                "agent": node,
                "output": result,
            })

        except Exception as exc:  # noqa: BLE001
            errored.add(node)
            yield _sse({
                "type": "step_error",
                "step": step_idx + 1,
                "agent": node,
                "error": str(exc),
            })

    yield _sse({
        "type": "pipeline_complete",
        "summary": {
            "total": len(topo),
            "completed": len(completed),
            "errored": len(errored),
            "duration_note": "wall-clock time not tracked server-side; measure on client",
        },
    })
