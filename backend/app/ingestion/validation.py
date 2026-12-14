from __future__ import annotations

from io import BytesIO
from pathlib import Path
import zipfile

import fitz
from docx import Document as load_docx
from pptx import Presentation

from app.config.settings import Settings
from app.documents.errors import DocumentValidationError
from app.schemas.documents import DocumentFormat, DocumentValidationResult


_GENERIC_CONTENT_TYPES = {"application/octet-stream", "binary/octet-stream"}
_CONTENT_TYPES = {
    DocumentFormat.PDF: {"application/pdf"},
    DocumentFormat.DOCX: {"application/vnd.openxmlformats-officedocument.wordprocessingml.document"},
    DocumentFormat.PPTX: {"application/vnd.openxmlformats-officedocument.presentationml.presentation"},
}


class DocumentValidator:
    """Validates extension, MIME hint, file signature, and parser readability."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def validate(
        self,
        content: bytes,
        filename: str,
        content_type: str | None = None,
    ) -> DocumentValidationResult:
        if not content:
            raise DocumentValidationError("DOCUMENT_EMPTY", "The uploaded document is empty")
        if len(content) > self.settings.document_max_bytes:
            raise DocumentValidationError(
                "DOCUMENT_FILE_TOO_LARGE",
                "The document exceeds the configured size limit",
                details={"max_bytes": self.settings.document_max_bytes},
            )

        document_format = self._format_from_extension(filename)
        self._validate_content_type(document_format, content_type)

        if document_format is DocumentFormat.PDF:
            return self._validate_pdf(content)
        if document_format is DocumentFormat.DOCX:
            return self._validate_docx(content)
        return self._validate_pptx(content)

    @staticmethod
    def _format_from_extension(filename: str) -> DocumentFormat:
        extension = Path(filename).suffix.lower()
        formats = {".pdf": DocumentFormat.PDF, ".docx": DocumentFormat.DOCX, ".pptx": DocumentFormat.PPTX}
        try:
            return formats[extension]
        except KeyError as exc:
            raise DocumentValidationError(
                "UNSUPPORTED_DOCUMENT_FORMAT",
                "Only PDF, DOCX, and PPTX documents are supported",
                details={"extension": extension or "missing"},
            ) from exc

    def _validate_content_type(self, document_format: DocumentFormat, content_type: str | None) -> None:
        normalized = (content_type or "").split(";", 1)[0].strip().lower()
        if normalized and normalized not in _GENERIC_CONTENT_TYPES and normalized not in _CONTENT_TYPES[document_format]:
            raise DocumentValidationError(
                "DOCUMENT_CONTENT_TYPE_MISMATCH",
                "The declared content type does not match the file extension",
            )

    def _validate_pdf(self, content: bytes) -> DocumentValidationResult:
        if not content.startswith(b"%PDF-"):
            raise DocumentValidationError("DOCUMENT_CONTENT_MISMATCH", "The file is not a valid PDF")
        try:
            with fitz.open(stream=content, filetype="pdf") as document:
                page_count = document.page_count
        except Exception as exc:
            raise DocumentValidationError("DOCUMENT_CORRUPTED", "The PDF could not be opened") from exc
        self._validate_page_limit(page_count)
        return DocumentValidationResult(format=DocumentFormat.PDF, file_size_bytes=len(content), unit_count=page_count, page_or_slide_count=page_count)

    def _validate_docx(self, content: bytes) -> DocumentValidationResult:
        self._validate_ooxml_package(content, DocumentFormat.DOCX)
        try:
            document = load_docx(BytesIO(content))
            unit_count = len(document.paragraphs) + len(document.tables)
        except Exception as exc:
            raise DocumentValidationError("DOCUMENT_CORRUPTED", "The DOCX could not be opened") from exc
        return DocumentValidationResult(format=DocumentFormat.DOCX, file_size_bytes=len(content), unit_count=unit_count)

    def _validate_pptx(self, content: bytes) -> DocumentValidationResult:
        self._validate_ooxml_package(content, DocumentFormat.PPTX)
        try:
            presentation = Presentation(BytesIO(content))
            slide_count = len(presentation.slides)
        except Exception as exc:
            raise DocumentValidationError("DOCUMENT_CORRUPTED", "The PPTX could not be opened") from exc
        self._validate_page_limit(slide_count)
        return DocumentValidationResult(format=DocumentFormat.PPTX, file_size_bytes=len(content), unit_count=slide_count, page_or_slide_count=slide_count)

    def _validate_page_limit(self, count: int) -> None:
        if count > self.settings.document_max_pages:
            raise DocumentValidationError(
                "DOCUMENT_PAGE_LIMIT_EXCEEDED",
                "The document exceeds the configured page or slide limit",
                details={"max_pages": self.settings.document_max_pages},
            )

    @staticmethod
    def _validate_ooxml_package(content: bytes, document_format: DocumentFormat) -> None:
        try:
            with zipfile.ZipFile(BytesIO(content)) as package:
                if package.testzip() is not None:
                    raise ValueError("The OOXML package contains a corrupt member")
                names = set(package.namelist())
                if "[Content_Types].xml" not in names:
                    raise ValueError("Missing OOXML content types")
                required = "word/document.xml" if document_format is DocumentFormat.DOCX else "ppt/presentation.xml"
                if required not in names:
                    raise ValueError("Unexpected OOXML package type")
        except (OSError, zipfile.BadZipFile, ValueError) as exc:
            raise DocumentValidationError("DOCUMENT_CONTENT_MISMATCH", "The file is not a valid OOXML document") from exc

