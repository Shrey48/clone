from typing import Dict
from Code.Assets.Tools.llm.client import LLMClient

def quality_score(question: str, answer: str, llm: LLMClient) -> Dict:
    reasons = llm.critique(question, answer, max_points=3)
    length_pen = 0.0
    if len(answer.split()) > 80:
        length_pen = 0.15
        reasons.append("Too long; consider brevity.")
    base = 0.8 - length_pen
    if len(answer.strip()) < 5:
        base = 0.2
    return {"score": round(max(0.0, min(1.0, base)), 3), "reasons": reasons}
