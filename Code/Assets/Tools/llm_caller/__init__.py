# classroom-friendly stub that *doesn't* call an LLM.
# it fabricates a simple, grammatical sentence from keywords.
def run(keywords: list[str]) -> str:
    if not keywords: 
        return ""
    head = keywords[0].capitalize()
    tail = ", ".join(keywords[1:]) if len(keywords) > 1 else ""
    core = f"{head} {('relates to ' + tail) if tail else 'is discussed'}"
    return core.strip().rstrip(",") + "."
