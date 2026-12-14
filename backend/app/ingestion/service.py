from __future__ import annotations

import logging
from uuid import UUID

from app.config.settings import Settings, get_settings
from app.documents.errors import DocumentEmptyError
from app.ingestion.chunking import ChunkingConfig, DocumentChunker
from app.ingestion.cleaning import clean_blocks
from app.ingestion.extraction import DocumentExtractor
from app.ingestion.validation import DocumentValidator
from app.schemas.documents import DocumentProcessingResult


logger = logging.getLogger(__name__)


class DocumentProcessingService:
    """Coordinates validation, extraction, cleaning, and deterministic chunking."""

    def __init__(
        self,
        settings: Settings | None = None,
        validator: DocumentValidator | None = None,
        extractor: DocumentExtractor | None = None,
        chunker: DocumentChunker | None = None,
    ) -> None:
        active_settings = settings or get_settings()
        self.validator = validator or DocumentValidator(active_settings)
        self.extractor = extractor or DocumentExtractor()
        self.chunker = chunker or DocumentChunker(
            ChunkingConfig(
                target_tokens=active_settings.rag_chunk_target_tokens,
                overlap_tokens=active_settings.rag_chunk_overlap_tokens,
                min_tokens=active_settings.rag_chunk_min_tokens,
                max_tokens=active_settings.rag_chunk_max_tokens,
            )
        )

    def process(
        self,
        content: bytes,
        filename: str,
        document_id: UUID,
        document_version_id: UUID,
        content_type: str | None = None,
    ) -> DocumentProcessingResult:
        validation = self.validator.validate(content, filename, content_type)
        extracted = self.extractor.extract(content, validation)
        blocks = clean_blocks(extracted)
        if not blocks:
            raise DocumentEmptyError("DOCUMENT_NO_TEXT", "The document contains no extractable text")
        chunks = self.chunker.chunk(blocks, document_id, document_version_id)
        if not chunks:
            raise DocumentEmptyError("DOCUMENT_NO_TEXT", "The document contains no chunkable text")
        logger.info(
            "document_processed",
            extra={
                "document_id": str(document_id),
                "document_version_id": str(document_version_id) if document_version_id else None,
                "format": validation.format.value,
                "block_count": len(blocks),
                "chunk_count": len(chunks),
            },
        )
        return DocumentProcessingResult(validation=validation, blocks=blocks, chunks=chunks)

