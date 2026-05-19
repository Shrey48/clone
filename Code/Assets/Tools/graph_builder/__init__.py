def run(chunks: list[dict], topics: list[dict]) -> dict:
    # simple coverage graph: topic -> total characters of its chunks
    size_by_chunk = {c["chunk_id"]: len(c["text"]) for c in chunks}
    cov = {}
    for t in topics:
        cov[t["topic_id"]] = sum(size_by_chunk.get(cid, 0) for cid in t["chunk_ids"])
    return {"coverage": cov}
