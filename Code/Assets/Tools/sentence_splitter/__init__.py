import re

# Common abbreviations that end with a dot but should NOT split sentences.
_ABBR = [
    "Mr", "Mrs", "Ms", "Dr", "Prof", "Sr", "Jr", "St",
    "Inc", "Ltd", "Co", "Mt", "Gov", "Sen", "Rep", "Gen"
]

_SENT_SPLIT_RX = re.compile(r'(?<=[.!?])\s+(?=[A-Z0-9])')  # fixed-width lookbehind only

def _protect_abbrev_dots(text: str, token: str = "<ABBR_DOT>") -> str:
    # Replace the dot after known abbreviations with a placeholder token
    # so the sentence splitter won’t cut there.
    # e.g., "Dr. Smith" -> "Dr<ABBR_DOT> Smith"
    if not text:
        return text
    # Build a regex like r'\b(?:Mr|Mrs|Dr)\.' and replace the final dot
    abbr_alt = "|".join(map(re.escape, _ABBR))
    rx = re.compile(rf'\b(?:{abbr_alt})\.')
    return rx.sub(lambda m: m.group(0)[:-1] + token, text)

def _restore_abbrev_dots(text: str, token: str = "<ABBR_DOT>") -> str:
    return text.replace(token, ".")

def run(text: str) -> list[str]:
    if not isinstance(text, str):
        return []
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return []

    # Protect abbreviation periods, split, then restore.
    protected = _protect_abbrev_dots(text)
    parts = _SENT_SPLIT_RX.split(protected)
    parts = [_restore_abbrev_dots(p).strip() for p in parts if p and p.strip()]

    # Optionally merge very short fragments with the next sentence (readability for the demo)
    merged, buf = [], []
    for s in parts:
        buf.append(s)
        if len(" ".join(buf)) > 80:
            merged.append(" ".join(buf).strip())
            buf = []
    if buf:
        merged.append(" ".join(buf).strip())
    return merged
