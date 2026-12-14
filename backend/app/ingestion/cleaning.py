from __future__ import annotations

import re
import unicodedata

from app.schemas.documents import ExtractedBlock


_ZERO_WIDTH = re.compile(r"[\u200b\u200c\u200d\ufeff]")
_HORIZONTAL_WHITESPACE = re.compile(r"[ \t\f\v]+")


def clean_text(value: str) -> str:
    """Normalize layout noise while retaining line and paragraph boundaries."""

    normalized = unicodedata.normalize("NFC", value)
    normalized = normalized.replace("\r\n", "\n").replace("\r", "\n")
    normalized = normalized.replace("\u00a0", " ")
    normalized = _ZERO_WIDTH.sub("", normalized)

    cleaned_lines: list[str] = []
    for line in normalized.split("\n"):
        if not line.strip():
            cleaned_lines.append("")
            continue
        cleaned_lines.append(_HORIZONTAL_WHITESPACE.sub(" ", line).strip())

    result = "\n".join(cleaned_lines)
    result = re.sub(r"\n{3,}", "\n\n", result)
    return result.strip()


def clean_blocks(blocks: list[ExtractedBlock]) -> list[ExtractedBlock]:
    cleaned: list[ExtractedBlock] = []
    for block in blocks:
        text = clean_text(block.text)
        if not text:
            continue
        cleaned.append(block.model_copy(update={"block_index": len(cleaned), "text": text}))
    return cleaned

