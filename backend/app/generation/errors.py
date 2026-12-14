from __future__ import annotations


class GenerationError(Exception):
    """Safe generation failure with a stable code and retryability flag."""

    def __init__(self, code: str, message: str, *, retryable: bool = False) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.retryable = retryable

