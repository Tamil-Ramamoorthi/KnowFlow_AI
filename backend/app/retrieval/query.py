from __future__ import annotations

import re
import unicodedata

from app.config.settings import Settings
from app.retrieval.errors import RetrievalError


class QueryPreprocessor:
    """Normalizes user text without removing technical terms or punctuation."""

    _zero_width = re.compile(r"[\u200b\u200c\u200d\ufeff]")
    _whitespace = re.compile(r"\s+")

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def normalize(self, query: str) -> str:
        if not isinstance(query, str):
            raise RetrievalError("INVALID_QUERY", "Query must be text")
        normalized = unicodedata.normalize("NFC", query)
        normalized = self._zero_width.sub("", normalized)
        normalized = self._whitespace.sub(" ", normalized).strip()
        if not normalized:
            raise RetrievalError("EMPTY_QUERY", "Query must contain non-whitespace text")
        if len(normalized) > self.settings.retrieval_max_query_chars:
            raise RetrievalError("QUERY_TOO_LONG", "Query exceeds the configured length limit")
        return normalized

