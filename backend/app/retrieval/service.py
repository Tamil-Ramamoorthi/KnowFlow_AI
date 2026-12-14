from __future__ import annotations

import json
import logging
from typing import Protocol
from uuid import UUID, uuid4

from app.auth.models import CurrentUser
from app.config.settings import Settings, get_settings
from app.embeddings.errors import EmbeddingServiceError
from app.embeddings.service import EmbeddingService
from app.integrations.chroma.repository import ChromaRepository, ChromaRepositoryError
from app.repositories.documents import DocumentValidationRepositoryError, SupabaseDocumentValidationRepository
from app.retrieval.errors import RetrievalError
from app.retrieval.query import QueryPreprocessor
from app.schemas.retrieval import (
    CanonicalValidationResult,
    RetrievedChunk,
    RetrievalDiagnostics,
    RetrievalRequest,
    RetrievalResponse,
)

logger = logging.getLogger(__name__)


class CanonicalChunkValidator(Protocol):
    async def validate_candidates(
        self,
        user: CurrentUser,
        candidate_ids: list[UUID],
        requested_document_ids: list[UUID],
        requested_version_ids: list[UUID],
    ) -> CanonicalValidationResult: ...


class RetrievalService:
    """Dense retrieval followed by canonical PostgreSQL validation."""

    def __init__(
        self,
        settings: Settings | None = None,
        embedding_service: EmbeddingService | None = None,
        chroma_repository: ChromaRepository | None = None,
        validator: CanonicalChunkValidator | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.embedding_service = embedding_service or EmbeddingService(self.settings)
        self.chroma_repository = chroma_repository or ChromaRepository(self.settings)
        self.validator = validator or SupabaseDocumentValidationRepository(self.settings)
        self.query_preprocessor = QueryPreprocessor(self.settings)

    async def retrieve(self, request: RetrievalRequest, user: CurrentUser) -> RetrievalResponse:
        query_id = uuid4()
        normalized_query = self.query_preprocessor.normalize(request.query)
        top_k = request.top_k or self.settings.retrieval_default_top_k
        threshold = request.similarity_threshold if request.similarity_threshold is not None else self.settings.retrieval_similarity_threshold
        max_results = request.max_results or self.settings.retrieval_max_results
        max_context_tokens = request.max_context_tokens or self.settings.retrieval_max_context_tokens

        try:
            query_vector = self.embedding_service.embed_texts([normalized_query])[0]
        except (EmbeddingServiceError, IndexError) as exc:
            if isinstance(exc, EmbeddingServiceError):
                code = exc.code
                retryable = exc.retryable
            else:
                code = "EMBEDDING_EMPTY_RESPONSE"
                retryable = False
            raise RetrievalError(code, "Query embedding could not be generated", retryable=retryable) from exc

        try:
            candidates = self.chroma_repository.query(
                query_vector,
                top_k=top_k,
                document_ids=request.document_ids,
                document_version_ids=request.document_version_ids,
            )
        except ChromaRepositoryError as exc:
            raise RetrievalError(exc.code, exc.message, retryable=exc.retryable) from exc

        threshold_candidates = [candidate for candidate in candidates if candidate.similarity_score >= threshold]
        threshold_rejected = len(candidates) - len(threshold_candidates)
        if not threshold_candidates:
            return self._empty_response(
                query_id,
                normalized_query,
                candidate_count=len(candidates),
                threshold_rejected_count=threshold_rejected,
            )

        try:
            validation = await self.validator.validate_candidates(
                user,
                [candidate.chunk_id for candidate in threshold_candidates],
                request.document_ids,
                request.document_version_ids,
            )
        except DocumentValidationRepositoryError as exc:
            raise RetrievalError(exc.code, exc.message, retryable=exc.retryable) from exc
        except Exception as exc:
            logger.exception("retrieval_canonical_validation_failed")
            raise RetrievalError("CANONICAL_VALIDATION_FAILED", "Canonical document validation failed", retryable=True) from exc

        canonical_by_id = {chunk.chunk_id: chunk for chunk in validation.chunks}
        rejected_ids = set(validation.rejected_chunk_ids)
        ordered = sorted(
            threshold_candidates,
            key=lambda candidate: (
                -candidate.similarity_score,
                str(candidate.document_id),
                str(candidate.document_version_id or UUID(int=0)),
                candidate.chunk_index,
                str(candidate.chunk_id),
            ),
        )
        selected: list[tuple[object, object]] = []
        seen_exact: set[str] = set()
        exact_duplicate_count = 0
        for candidate in ordered:
            canonical = canonical_by_id.get(candidate.chunk_id)
            if canonical is None:
                rejected_ids.add(candidate.chunk_id)
                continue
            # Defense in depth: a canonical row must agree with the derived index
            # on identity and requested scope before it can become evidence.
            if canonical.document_id != candidate.document_id or canonical.document_version_id != candidate.document_version_id:
                rejected_ids.add(candidate.chunk_id)
                continue
            if canonical.document_id not in set(request.document_ids):
                rejected_ids.add(candidate.chunk_id)
                continue
            if request.document_version_ids and canonical.document_version_id not in set(request.document_version_ids):
                rejected_ids.add(candidate.chunk_id)
                continue
            exact_key = ":".join(
                (
                    str(canonical.document_id),
                    str(canonical.document_version_id),
                    canonical.content_sha256,
                    json.dumps(canonical.source_location.model_dump(mode="json"), sort_keys=True, separators=(",", ":")),
                )
            )
            if exact_key in seen_exact:
                exact_duplicate_count += 1
                continue
            seen_exact.add(exact_key)
            selected.append((candidate, canonical))

        overlap_count = self._count_overlaps(selected)
        rejected_count = len(rejected_ids)
        results: list[RetrievedChunk] = []
        context_token_count = 0
        context_limited = False
        for candidate, canonical in selected:
            if len(results) >= max_results:
                context_limited = True
                break
            chunk_tokens = max(1, len(canonical.text.split()))
            if context_token_count + chunk_tokens > max_context_tokens:
                context_limited = True
                continue
            context_token_count += chunk_tokens
            results.append(
                RetrievedChunk(
                    query_id=query_id,
                    document_id=canonical.document_id,
                    document_version_id=canonical.document_version_id,
                    chunk_id=canonical.chunk_id,
                    text=canonical.text,
                    distance=candidate.distance,
                    similarity_score=candidate.similarity_score,
                    source_location=canonical.source_location,
                    retrieval_rank=len(results) + 1,
                    evidence_metadata={
                        "content_sha256": canonical.content_sha256,
                        "embedding_model": canonical.embedding_model,
                        "embedding_dimension": canonical.embedding_dimension,
                    },
                )
            )

        warnings: list[str] = []
        if rejected_count:
            warnings.append("Some vector candidates were rejected by canonical ownership, version, or index-status validation")
        if overlap_count:
            warnings.append("Overlapping chunks were retained because overlap alone is not evidence of duplication")
        status = "partial" if rejected_count and results else "no_results" if not results else "ok"
        return RetrievalResponse(
            query_id=query_id,
            normalized_query=normalized_query,
            results=results,
            diagnostics=RetrievalDiagnostics(
                candidate_count=len(candidates),
                threshold_rejected_count=threshold_rejected,
                unauthorized_or_stale_count=rejected_count,
                exact_duplicate_count=exact_duplicate_count,
                overlap_count=overlap_count,
                returned_count=len(results),
                context_token_count=context_token_count,
                context_limited=context_limited,
                partial=status == "partial",
                status=status,
                warnings=warnings,
            ),
        )

    @staticmethod
    def _empty_response(
        query_id: UUID,
        normalized_query: str,
        *,
        candidate_count: int,
        threshold_rejected_count: int,
    ) -> RetrievalResponse:
        return RetrievalResponse(
            query_id=query_id,
            normalized_query=normalized_query,
            diagnostics=RetrievalDiagnostics(
                candidate_count=candidate_count,
                threshold_rejected_count=threshold_rejected_count,
                unauthorized_or_stale_count=0,
                exact_duplicate_count=0,
                overlap_count=0,
                returned_count=0,
                context_token_count=0,
                status="no_results",
            ),
        )

    @staticmethod
    def _count_overlaps(selected: list[tuple[object, object]]) -> int:
        count = 0
        for index, (_, first) in enumerate(selected):
            for _, second in selected[index + 1 :]:
                if first.document_id != second.document_id or first.document_version_id != second.document_version_id:
                    continue
                if RetrievalService._locations_overlap(first.source_location, second.source_location):
                    count += 1
        return count

    @staticmethod
    def _locations_overlap(first: object, second: object) -> bool:
        if first.type != second.type:
            return False
        if first.type == "pdf_page":
            return bool(first.page_start <= second.page_end and second.page_start <= first.page_end)
        if first.type == "pptx_slide":
            return bool(first.slide_start <= second.slide_end and second.slide_start <= first.slide_end)
        if first.paragraph_start is None or second.paragraph_start is None:
            return first.table_index is not None and first.table_index == second.table_index
        return bool(first.paragraph_start <= second.paragraph_end and second.paragraph_start <= first.paragraph_end)
