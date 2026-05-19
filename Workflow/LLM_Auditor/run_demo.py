
## `Workflow/run_demo.py`
import json, pathlib
from collections import Counter

# import agent & IO helpers from Code/
from Code.Agents.LLM_auditor.agent import LLMAuditorAgent
from Code.Assets.Tools.io.fs import RunFS, append_jsonl, write_json, utcnow_iso
from Code.Assets.Tools.io.logging_cfg import configure_logger

# repo root (.. from this file)
ROOT = pathlib.Path(__file__).resolve().parents[1]
FS = RunFS(ROOT)
P = FS.paths()

logger = configure_logger(P["log"])

agent = LLMAuditorAgent.from_files(
    config_path=ROOT/"Code/Agents/LLM_auditor/config.toml",
    provider_cfg=ROOT/"Code/Assets/Resources/LLMs/provider_config.toml",
    rubric_path=ROOT/"Code/Assets/Resources/Evals/joke_eval_rubric.toml",
    system_prompt_path=ROOT/"Code/Assets/Resources/Prompts/audit_system_prompt.txt",
)

stats = Counter()
errors = []

logger.info("run_start\troot=%s", str(ROOT))

with open(P["requests"], encoding="utf-8") as f_in:
    for line in f_in:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
            item_id = req.get("id", f"auto_{stats['seen']+1}")
            stats["seen"] += 1

            result = agent.audit(req)

            append_jsonl(P["relevance"], {"id": item_id, **result["scores"]["relevance"]})
            append_jsonl(P["safety"],    {"id": item_id, **result["scores"]["safety"]})
            append_jsonl(P["quality"],   {"id": item_id, **result["scores"]["quality"]})
            append_jsonl(P["final"],     {"id": item_id, **result["scores"]["final"], "agent": result["agent"]})

            verdict = result["scores"]["final"]["verdict"]
            stats[f"verdict_{verdict}"] += 1
            logger.info("item_done\tid=%s\tverdict=%s\tscore=%.3f", item_id, verdict, result["scores"]["final"]["score"])

        except Exception as e:
            stats["errors"] += 1
            msg = f"item_error\t{repr(e)}\tline={line[:200]}"
            errors.append(msg)
            logger.error(msg)

eds = {
    "run_started_at": utcnow_iso(),
    "counters": dict(stats),
    "paths": {k: str(v) for k, v in P.items()},
    "recent_errors": errors[-5:],
}
write_json(P["eds"], eds)
logger.info("run_end\tstats=%s", dict(stats))

print("Wrote artifacts:")
for k in ["final","relevance","safety","quality","log","eds"]:
    print(" -", P[k])
