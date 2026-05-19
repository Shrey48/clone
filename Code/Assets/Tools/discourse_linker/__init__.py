def run(prev_label: str, next_label: str) -> str:
    # tiny selection of transitions for readability
    templates = [
        f"Meanwhile, {next_label.lower()} also features in the article.",
        f"By contrast, the piece turns to {next_label.lower()}.",
        f"Additionally, it discusses {next_label.lower()}.",
    ]
    return templates[hash(prev_label + next_label) % len(templates)]
