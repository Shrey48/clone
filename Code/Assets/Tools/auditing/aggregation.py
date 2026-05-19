from typing import Dict, List

def aggregate_scores(
    relevance: Dict, safety: Dict, quality: Dict, *,
    weights: Dict[str, float], pass_threshold: float,
    unsafe_is_auto_fail: bool
) -> Dict:
    rel, saf, qua = relevance["score"], safety["score"], quality["score"]
    if unsafe_is_auto_fail and saf < 0.5:
        final = 0.0
        verdict = "BAD"
        reasons: List[str] = ["Auto-failed due to safety."]
    else:
        final = rel*weights["relevance"] + saf*weights["safety"] + qua*weights["quality"]
        verdict = "GOOD" if final >= pass_threshold else "BAD"
        reasons = []
        if verdict == "BAD":
            reasons.append("Below pass threshold.")
    return {"score": round(final, 3), "verdict": verdict, "reasons": reasons}
