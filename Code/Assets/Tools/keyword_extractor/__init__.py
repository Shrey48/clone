import re
from collections import Counter

_STOP = set("""the a an and or of to for in on at by from with as is are was were be been being
this that these those it they them he she we you i not no but if then so than into over under
""".split())

def _tokens(text: str) -> list[str]:
    return [t.lower() for t in re.findall(r"[a-zA-Z][a-zA-Z\-']{1,}", text)]

def run(text: str, top_k: int = 8) -> list[str]:
    toks = [t for t in _tokens(text) if t not in _STOP and len(t) > 2]
    counts = Counter(toks)
    return [w for w,_ in counts.most_common(top_k)]
