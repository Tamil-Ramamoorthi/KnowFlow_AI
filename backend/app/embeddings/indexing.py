from __future__ import annotations

import logging
from collections.abc import Sequence
from uuid import UUID

from app.embeddings.errors import EmbeddingServiceError
from app.embeddings.service import EmbeddingService
from app.integrations.chroma.repository import ChromaRepository, ChromaRepositoryError
from app.schemas.documents import DocumentChunk
from app.schemas.embeddings import IndexingResult, VectorRecord


logger = logging.getLogger(__name__)


class DocumentIndexingService:
    """Embeds canonical chunks and atomically reports derived-index progress."""

    def __init__(self, embedding_service: EmbeddingService, repository: ChromaRepository, batch_size: int | None = None) -> None:
        self.embedding_service = embedding_service
        self.repository = repository
        self.batch_size = batch_size or embedding_service.settings.embedding_batch_size

    def index_document(self, chunks: Sequence[DocumentChunk]) -> IndexingResult:
        if not chunks:
            raise ValueError("At least one document chunk is required")
        document_id = chunks[0].document_id
        version_id = chunks[0].document_version_id
        if version_id is None:
            raise ValueError("Indexing requires a document version ID")
        if any(chunk.document_id != document_id or chunk.document_version_id != version_id for chunk in chunks):
            raise ValueError("All chunks in an indexing operation must belong to one document version")
        if len({chunk.chunk_id for chunk in chunks}) != len(chunks):
            raise ValueError("Indexing input contains duplicate chunk IDs")

        expected = len(chunks)
        written_ids: list[str] = []
        existing_ids: set[str] = set()
        try:
            vectors = self.embedding_service.embed_chunks(chunks)
            records = [
                VectorRecord(
                    chunk_id=chunk.chunk_id,
                    document_id=chunk.document_id,
                    document_version_id=chunk.document_version_id,
                    chunk_index=chunk.chunk_index,
                    text=chunk.text,
                    content_hash=chunk.content_sha256,
                    source_location=chunk.source_location,
                    embedding=vector.values,
                    embedding_model=vector.model,
                    embedding_dimension=vector.dimension,
                )
                for chunk, vector in zip(chunks, vectors, strict=True)
            ]
            existing_ids = set(self.repository.list_ids(document_id, version_id))
            for start in range(0, len(records), self.batch_size):
                batch = records[start : start + self.batch_size]
                self.repository.upsert(batch)
                written_ids.extend(self.repository.chroma_id(record.chunk_id) for record in batch)

            new_ids = set(written_ids)
            stale_ids = sorted(existing_ids - new_ids)
            if stale_ids:
                self.repository.delete_ids(stale_ids)
            return IndexingResult(
                status="indexed",
                document_id=document_id,
                document_version_id=version_id,
                expected_chunks=expected,
                indexed_chunks=expected,
                failed_chunks=0,
                embedding_model=self.embedding_service.settings.embedding_model,
                embedding_dimension=self.embedding_service.settings.embedding_dimension,
            )
        except (EmbeddingServiceError, ChromaRepositoryError) as exc:
            cleanup_ids = sorted(set(written_ids) - existing_ids)
            if cleanup_ids:
                try:
                    self.repository.delete_ids(cleanup_ids)
                except ChromaRepositoryError:
                    logger.exception("document_indexing_cleanup_failed", extra={"document_id": str(document_id)})
            indexed_count = len(written_ids)
            logger.error(
                "document_indexing_incomplete",
                extra={"document_id": str(document_id), "expected_chunks": expected, "error_code": exc.code},
            )
            return IndexingResult(
                status="partial" if indexed_count or isinstance(exc, ChromaRepositoryError) else "failed",
                document_id=document_id,
                document_version_id=version_id,
                expected_chunks=expected,
                indexed_chunks=indexed_count,
                failed_chunks=max(expected - indexed_count, 0),
                embedding_model=self.embedding_service.settings.embedding_model,
                embedding_dimension=self.embedding_service.settings.embedding_dimension,
                error_code=exc.code,
                error_message=exc.message,
            )
