from __future__ import annotations


def chunk_text(text: str, size: int = 2000) -> list[str]:
    if size <= 0:
        msg = "size must be positive"
        raise ValueError(msg)
    if not text:
        return []
    return [text[i : i + size] for i in range(0, len(text), size)]