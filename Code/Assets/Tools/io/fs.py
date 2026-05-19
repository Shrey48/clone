from pathlib import Path
import json, datetime as dt

class RunFS:
    def __init__(self, root: Path):
        self.root = root
        self.primary = root / "Data/Primary"
        self.secondary = root / "Data/Secondary"
        self.tertiary = root / "Data/Tertiary"
        self.logs = root / "Data/Logs"
        self.eds = root / "Data/EDS"
        for p in [self.primary, self.secondary, self.tertiary / "intermediate", self.tertiary / "final", self.logs, self.eds]:
            p.mkdir(parents=True, exist_ok=True)

    def paths(self):
        return {
            "requests": self.primary / "requests.jsonl",
            "relevance": self.tertiary / "intermediate/relevance.jsonl",
            "safety": self.tertiary / "intermediate/safety.jsonl",
            "quality": self.tertiary / "intermediate/quality.jsonl",
            "final": self.tertiary / "final/audit_results.jsonl",
            "log": self.logs / "run.log",
            "eds": self.eds / "run_snapshot.json",
            "external_refs": self.secondary / "external_refs.json",
        }

def append_jsonl(path: Path, obj: dict):
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(obj, ensure_ascii=False) + "\n")

def write_json(path: Path, obj: dict):
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8")

def utcnow_iso():
    return dt.datetime.utcnow().replace(tzinfo=dt.timezone.utc).isoformat()
