"""
LLM-based orchestration: accepts a task + agent registry,
runs Granite inference, and parses the output into plan triples.

Model loading is LAZY — importing this module does NOT download anything.
"""

from __future__ import annotations

import re
import asyncio
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# Lazy model state
# ---------------------------------------------------------------------------

_model = None
_tokenizer = None
_device: Optional[str] = None
_model_id: str = "ibm-granite/granite-4.0-h-1b"


def _ensure_model() -> None:
    """Load the model into process memory (once)."""
    global _model, _tokenizer, _device

    if _model is not None:
        return  # already loaded

    import os
    os.environ.setdefault("TRANSFORMERS_VERBOSITY", "error")

    import warnings
    warnings.filterwarnings("ignore")

    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    _device = "mps" if torch.backends.mps.is_available() else "cpu"
    print(f"[orchestrate] Loading model {_model_id} on {_device} …")

    _tokenizer = AutoTokenizer.from_pretrained(_model_id)
    _model = AutoModelForCausalLM.from_pretrained(
        _model_id,
        torch_dtype=torch.float32,
    ).to(_device)
    _model.eval()
    print("[orchestrate] Model ready.")


# ---------------------------------------------------------------------------
# System prompt builder
# ---------------------------------------------------------------------------

def _build_system_prompt(agents: List[Dict[str, Any]]) -> str:
    prompt = (
        "ROLE: You infer a minimal functional workflow from an agent registry JSON.\n"
        "TASK: Output only tuples showing agent connectivity using 3 relation types:\n"
        "  • seq → one→one\n"
        "  • branch → one→many\n"
        "  • aggregate → many→one (aggregator is the TARGET)\n"
        "FORMAT: (source_agent_id, relation, target_agent_id)\n"
        "DO NOT: explain, describe, or include unused agents.\n"
        "RULES:\n"
        "  1) Match output streams of one agent to input streams of another.\n"
        "  2) If one output matches several inputs → branch.\n"
        "  3) If several outputs feed one input → aggregate.\n"
        "  4) Keep only essential paths from entry to final output.\n"
        "  5) Use agent IDs exactly as in the registry JSON.\n"
        "OUTPUT: one tuple per line.\n"
        "EXAMPLES (structure only):\n"
        "  (controller, branch, sensor-agent)\n"
        "  (sensor-agent, aggregate, analyzer)\n"
        "  (analyzer, seq, reporter)\n"
        "NOW: Read the registry and output only the tuples.\n"
        "\nAvailable Agents:\n"
    )

    for agent in agents:
        inp = agent.get("input_data_streams", {})
        out = agent.get("output_data_streams", {})
        prompt += (
            f"- {agent.get('name', agent.get('id', '?'))} "
            f"(ID: {agent.get('id', '?')}): {agent.get('description', '')}\n"
            f"  Capabilities: {', '.join(agent.get('capabilities', []))}\n"
            f"  Mandatory Inputs: {', '.join(inp.get('mandatory', []))}\n"
            f"  Optional Inputs: {', '.join(inp.get('optional', []))}\n"
            f"  Mandatory Outputs: {', '.join(out.get('mandatory', []))}\n"
            f"  Optional Outputs: {', '.join(out.get('optional', []))}\n\n"
        )

    return prompt


# ---------------------------------------------------------------------------
# Synchronous inference (run in executor to stay async-friendly)
# ---------------------------------------------------------------------------

def _run_inference_sync(task: str, agents: List[Dict[str, Any]]) -> str:
    import torch

    _ensure_model()

    system_prompt = _build_system_prompt(agents)
    user_prompt = (
        "You have access to the full list of agents, their capabilities, and data streams.\n"
        "Using that information, execute the following TASK with precision.\n\n"
        f"TASK: {task}\n\n"
        "Remember:\n"
        "- Stay concise; output only the tuples.\n"
        "- Do not repeat the task or restate information.\n"
        "- Preserve order from upstream to downstream agents.\n"
        "- Ensure relations obey seq/branch/aggregate semantics.\n"
        "Begin now."
    )

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]

    inputs = _tokenizer.apply_chat_template(  # type: ignore[union-attr]
        messages,
        add_generation_prompt=True,
        tokenize=True,
        return_dict=True,
        return_tensors="pt",
    ).to(_device)

    with torch.no_grad():
        outputs = _model.generate(  # type: ignore[union-attr]
            **inputs,
            max_new_tokens=512,
            do_sample=True,
            temperature=0.7,
            top_p=0.95,
            use_cache=True,
        )

    new_tokens = outputs[0][inputs["input_ids"].shape[-1]:]
    return _tokenizer.decode(new_tokens, skip_special_tokens=True)  # type: ignore[union-attr]


# ---------------------------------------------------------------------------
# Triple parser
# ---------------------------------------------------------------------------

# Matches:  (agent-a, seq, agent-b)  or  (agent-a, branch, agent-b)
_TRIPLE_RE = re.compile(
    r"\(\s*([^,)]+?)\s*,\s*([^,)]+?)\s*,\s*([^,)]+?)\s*\)",
    re.IGNORECASE,
)

_OP_ALIASES: Dict[str, str] = {
    "seq": "seq",
    "sequential": "seq",
    "branch": "brn",
    "bran": "brn",
    "branching": "brn",
    "brn": "brn",
    "aggregate": "agg",
    "aggregator": "agg",
    "merge": "agg",
    "agg": "agg",
}


def parse_triples(raw_output: str) -> List[Dict[str, str]]:
    """Extract (from, op, to) dicts from free-form LLM text."""
    triples: List[Dict[str, str]] = []
    seen: set[str] = set()

    for match in _TRIPLE_RE.finditer(raw_output):
        from_agent = match.group(1).strip()
        raw_op = match.group(2).strip().lower()
        to_agent = match.group(3).strip()

        op = _OP_ALIASES.get(raw_op, "seq")

        key = f"{from_agent}::{op}::{to_agent}"
        if key in seen:
            continue
        seen.add(key)

        triples.append({"from": from_agent, "op": op, "to": to_agent})

    return triples


# ---------------------------------------------------------------------------
# Public async entry point
# ---------------------------------------------------------------------------

async def orchestrate(task: str, agents: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Non-blocking orchestration:
    - Runs the blocking model inference in a thread-pool executor.
    - Returns { triples, raw_output }.
    """
    loop = asyncio.get_event_loop()

    # Convert Pydantic models → plain dicts if needed
    agents_dicts = [
        (a.model_dump(by_alias=True) if hasattr(a, "model_dump") else dict(a))
        for a in agents
    ]

    raw_output: str = await loop.run_in_executor(
        None, _run_inference_sync, task, agents_dicts
    )

    triples = parse_triples(raw_output)

    return {"triples": triples, "raw_output": raw_output}
