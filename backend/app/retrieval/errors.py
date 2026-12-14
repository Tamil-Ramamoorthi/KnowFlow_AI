from __future__ import annotations


class RetrievalError(Exception):
    """Safe retrieval failure with a stable public error code."""

    def __init__(self, code: str, message: str, *, retryable: bool = False, partial: bool = False) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.retryable = retryable
        self.partial = partial

