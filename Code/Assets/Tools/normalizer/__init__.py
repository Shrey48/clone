def run(text: str) -> str:
    # very light cleanup for a classroom demo
    return (
        text.replace("\r\n", "\n").replace("“", '"').replace("”", '"')
            .replace("’", "'").replace("–", "-").strip()
    )
