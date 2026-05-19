def run(sentence: str) -> bool:
    # toy guard: keep sentences that are at least 8 chars and end with punctuation
    s = sentence.strip()
    return len(s) >= 8 and s[-1] in ".?!"
