# super-naive "clustering": assign each chunk to the keyword it mentions most.
# works fine for a demo; keeps code tiny.

def run(chunks: list[dict], max_topics: int = 5) -> list[dict]:
    # collect per-chunk keyword hints
    topic_map = {}
    for ch in chunks:
        kws = ch.get("keywords", [])
        best = kws[0] if kws else None
        if not best: 
            best = "misc"
        topic_map.setdefault(best, []).append(ch["chunk_id"])
    # cap topics
    topics = []
    for i, (kw, ch_ids) in enumerate(sorted(topic_map.items(), key=lambda kv: -len(kv[1]))[:max_topics]):
        topics.append({
            "topic_id": f"t{i+1}",
            "label": kw.capitalize(),
            "keywords": [kw],
            "chunk_ids": ch_ids,
            "summary": f"Mentions of '{kw}'."
        })
    return topics
