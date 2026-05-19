import glob, os
from ...Assets.Tools.normalizer import run as normalize
from ...Assets.Tools.sentence_splitter import run as split
from ...Assets.Tools.keyword_extractor import run as kw

def run(input_glob: str, max_chunk_sentences: int = 3) -> dict:
    files = sorted(glob.glob(input_glob))
    if not files:
        raise FileNotFoundError(f"No files matched {input_glob}")
    path = files[0]
    with open(path, "r", encoding="utf-8") as f:
        raw = f.read()
    text = normalize(raw)
    sents = split(text)
    chunks, cur, cid = [], [], 1
    for s in sents:
        cur.append(s)
        if len(cur) >= max_chunk_sentences:
            chunks.append({"chunk_id": f"c{cid}", "text": " ".join(cur)})
            cur, cid = [], cid + 1
    if cur:
        chunks.append({"chunk_id": f"c{cid}", "text": " ".join(cur)})
    for ch in chunks:
        ch["keywords"] = kw(ch["text"], top_k=5)
    return {"doc_id": os.path.basename(path), "chunks": chunks, "meta": {"source": path}}
