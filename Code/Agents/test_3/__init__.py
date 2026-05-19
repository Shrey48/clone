from ...Assets.Tools.llm_caller import run as llm
from ...Assets.Tools.validator import run as valid

def run(ingest_output: dict, topics_output: dict, sentences_per_topic: int = 2) -> dict:
    recon = []
    ch_by_id = {c["chunk_id"]: c for c in ingest_output["chunks"]}
    for t in topics_output["topics"]:
        kws = list(t.get("keywords", []))
        for cid in t["chunk_ids"]:
            k2 = ch_by_id.get(cid, {}).get("keywords", [])
            if k2: kws.append(k2[0])
        seen, merged = set(), []
        for k in kws:
            if k not in seen:
                merged.append(k); seen.add(k)
        sents, count = [], 0
        for _ in range(sentences_per_topic * 2):
            s = llm(merged[:6])
            if valid(s):
                sents.append(s); count += 1
                if count >= sentences_per_topic: break
            merged = merged[1:] + merged[:1]
        recon.append({"topic_id": t["topic_id"], "sentences": sents or [llm(list(t.get("keywords", [])))]})
    return {"doc_id": ingest_output["doc_id"], "reconstructions": recon}
