class DocumentProcessingError(Exception):
    """Safe, structured error raised by document validation or processing."""

    def __init__(
        self,
        code: str,
        message: str,
        *,
        details: dict[str, object] | None = None,
        status_code: int = 422,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.details = details or {}
        self.status_code = status_code


class DocumentValidationError(DocumentProcessingError):
    """The file does not satisfy the supported document contract."""


class DocumentExtractionError(DocumentProcessingError):
    """The file passed validation but could not be read safely."""


class DocumentEmptyError(DocumentProcessingError):
    """The file contains no extractable text."""

