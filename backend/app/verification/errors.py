from __future__ import annotations


class VerificationError(Exception):
    """Safe verification failure with stable code and retryability."""

    def __init__(self, code: str, message: str, *, retryable: bool = False) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.retryable = retryable

