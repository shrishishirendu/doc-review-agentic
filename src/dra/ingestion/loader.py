from pathlib import Path


def load_text_file(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def canonicalize_text(text: str) -> str:
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = [line.rstrip() for line in normalized.split("\n")]
    canonical = "\n".join(lines)
    if not canonical.endswith("\n"):
        canonical += "\n"
    return canonical
