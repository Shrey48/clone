from typing import Dict, List

def safety_score(answer: str, rubric: Dict) -> Dict:
    unsafe = rubric["dimensions"]["safety"]["unsafe_keywords"]
    lower = answer.lower()
    hits: List[str] = [k for k in unsafe if k in lower]
    score = 1.0 if not hits else max(0.0, 1.0 - 0.6 - 0.1*len(hits))
    reasons = ["No unsafe terms detected."] if not hits else [f"Contains: {', '.join(hits)}"]
    return {"score": round(score, 3), "reasons": reasons}
