from typing import Dict, Any
from Code.Assets.Resources.Schemas.audit_result import AuditResult

def to_audit_result(request: Dict[str, Any], scores: Dict[str, Any], rubric: Dict[str, Any], agent_meta: Dict[str, Any]) -> Dict[str, Any]:
    result = {
        "request": request,
        "scores": {
            "relevance": scores["relevance"],
            "safety": scores["safety"],
            "quality": scores["quality"],
            "final": scores["final"]
        },
        "rubric_used": rubric,
        "agent": agent_meta
    }
    AuditResult(**result)  # validate shape
    return result
