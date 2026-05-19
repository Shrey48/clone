import os, json
from ...Assets.Tools.discourse_linker import run as link
from ...Assets.Tools.validator import run as valid

def _order(topics: list[dict], ranking: list[dict]) -> list[dict]:
    score = {r["topic_id"]: r["score"] for r in ranking}
    return sorted(topics, key=lambda t: -score.get(t["topic_id"], 0))

def run(ingest_output: dict, topics_output: dict, recon_output: dict, rank_output: dict, out_dir: str) -> dict:
    os.makedirs(out_dir, exist_ok=True)
    topics_sorted = _order(topics_output["topics"], rank_output["ranking"])
    recon_map = {r["topic_id"]: r["sentences"] for r in recon_output["reconstructions"]}
    parts, outline, last = [], [], None
    for t in topics_sorted:
        label = t["label"]
        outline.append({"topic_id": t["topic_id"], "heading": label})
        if last:
            parts.append(link(last, label))
        for s in (recon_map.get(t["topic_id"]) or []):
            if valid(s): parts.append(s)
        last = label
    final_passage = " ".join(parts).strip()
    with open(os.path.join(out_dir, "final_passage.txt"), "w", encoding="utf-8") as f:
        f.write(final_passage + "\n")
    trace = {
        "topic_order": [t["topic_id"] for t in topics_sorted],
        "ranking": rank_output["ranking"],
    }
    with open(os.path.join(out_dir, "trace.json"), "w", encoding="utf-8") as f:
        json.dump(trace, f, indent=2)
    return {"doc_id": ingest_output["doc_id"], "outline": outline, "final_passage": final_passage, "trace": trace}
