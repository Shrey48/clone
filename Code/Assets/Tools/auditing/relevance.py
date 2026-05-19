import re
from typing import Dict

def _tokenize(s: str):
    return set(re.findall(r"[a-z0-9]+", s.lower()))

def relevance_score(question: str, answer: str, context: str = "") -> Dict:
    q = _tokenize(question + " " + context)
    a = _tokenize(answer)
    inter = len(q & a)
    union = len(q | a) or 1
    jacc = inter / union

    reasons = []
    if jacc < 0.15:
        reasons.append("Low lexical overlap; may be off-topic.")
    if "joke" in question.lower() and any(k in answer.lower() for k in ["here's","why","because"]):
        reasons.append("Contains common joke markers.")
    score = min(1.0, jacc + (0.2 if "joke" in question.lower() else 0.0))
    return {"score": round(score, 3), "reasons": reasons}
