class EmbeddingServiceError(Exception):
    """Safe error raised by the Ollama embedding adapter."""

    def __init__(self, code: str, message: str, *, retryable: bool = False) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.retryable = retryable


class IndexingError(Exception):
    """Safe error raised when vector indexing cannot complete."""

    def __init__(self, code: str, message: str, *, partial: bool = False) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.partial = partial

