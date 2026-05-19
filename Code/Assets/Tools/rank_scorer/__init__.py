def run(graph: dict, topics: list[dict]) -> list[dict]:
    cov = graph.get("coverage", {})
    # normalize 0..1
    if not cov:
        return [{"topic_id": t["topic_id"], "score": 0.5} for t in topics]
    mx = max(cov.values()) or 1
    out = [{"topic_id": t["topic_id"], "score": round(cov.get(t["topic_id"],0)/mx, 3)} for t in topics]
    return sorted(out, key=lambda x: -x["score"])
