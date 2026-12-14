from __future__ import annotations

import asyncio
from uuid import UUID

import pytest

from app.auth.models import CurrentUser
from app.config.settings import Settings
from app.retrieval.errors import RetrievalError
from app.retrieval.service import RetrievalService
from app.schemas.documents import SourceLocation
from app.schemas.retrieval import CanonicalChunkRecord, CanonicalValidationResult, ChromaQueryCandidate, RetrievalRequest


DOC = UUID("11111111-1111-4111-8111-111111111111")
VERSION = UUID("22222222-2222-4222-8222-222222222222")
OWNER = UUID("33333333-3333-4333-8333-333333333333")
CHUNK_ONE = UUID("44444444-4444-4444-8444-444444444444")
CHUNK_TWO = UUID("55555555-5555-4555-8555-555555555555")


def settings(**overrides: object) -> Settings:
    values: dict[str, object] = {
        "_env_file": None,
        "EMBEDDING_MODEL": "nomic-embed-text:latest",
        "EMBEDDING_DIMENSION": 3,
        "RAG_DENSE_TOP_K": 5,
        "RAG_SIMILARITY_THRESHOLD": 0.35,
        "RAG_MAX_RETRIEVAL_RESULTS": 10,
        "RAG_MAX_CONTEXT_TOKENS": 6000,
    }
    values.update(overrides)
    return Settings(**values)


class FakeEmbeddingService:
    def __init__(self, values: list[float] | None = None) -> None:
        self.values = values or [0.1, 0.2, 0.3]
        self.queries: list[str] = []

    def embed_texts(self, values: list[str]) -> list[list[float]]:
        self.queries.extend(values)
        return [self.values]


class FakeChroma:
    def __init__(self, candidates: list[ChromaQueryCandidate]) -> None:
        self.candidates = candidates
        self.received: dict[str, object] = {}

    def query(self, embedding: list[float], **kwargs: object) -> list[ChromaQueryCandidate]:
        self.received = {"embedding": embedding, **kwargs}
        return self.candidates


class FakeValidator:
    def __init__(self, chunks: list[CanonicalChunkRecord], rejected: list[UUID] | None = None) -> None:
        self.chunks = chunks
        self.rejected = rejected or []
        self.received: list[UUID] = []

    async def validate_candidates(self, user: CurrentUser, candidate_ids: list[UUID], requested_document_ids: list[UUID], requested_version_ids: list[UUID]) -> CanonicalValidationResult:
        self.received = candidate_ids
        return CanonicalValidationResult(chunks=self.chunks, rejected_chunk_ids=self.rejected)


def user() -> CurrentUser:
    return CurrentUser(id=str(OWNER), email="student@example.test", email_verified=True, claims={})


def candidate(chunk_id: UUID, score: float, index: int) -> ChromaQueryCandidate:
    return ChromaQueryCandidate(
        chunk_id=chunk_id,
        document_id=DOC,
        document_version_id=VERSION,
        chunk_index=index,
        distance=1 - score,
        similarity_score=score,
    )


def canonical(chunk_id: UUID, text: str, index: int, page: int) -> CanonicalChunkRecord:
    return CanonicalChunkRecord(
        chunk_id=chunk_id,
        document_id=DOC,
        document_version_id=VERSION,
        chunk_index=index,
        text=text,
        content_sha256=f"{index + 1:064x}",
        source_location=SourceLocation(type="pdf_page", page_start=page, page_end=page, display=f"Page {page}"),
        embedding_model="nomic-embed-text:latest",
        embedding_dimension=3,
    )


def test_retrieval_embeds_query_filters_and_returns_canonical_evidence() -> None:
    active_settings = settings()
    embedding = FakeEmbeddingService()
    chroma = FakeChroma([candidate(CHUNK_ONE, 0.91, 0), candidate(CHUNK_TWO, 0.72, 1)])
    validator = FakeValidator([canonical(CHUNK_ONE, "canonical first evidence", 0, 1), canonical(CHUNK_TWO, "canonical second evidence", 1, 2)])
    service = RetrievalService(active_settings, embedding, chroma, validator)

    response = asyncio.run(service.retrieve(RetrievalRequest(query="  What  is   paging? ", document_ids=[DOC]), user()))

    assert embedding.queries == ["What is paging?"]
    assert chroma.received["document_ids"] == [DOC]
    assert [item.chunk_id for item in response.results] == [CHUNK_ONE, CHUNK_TWO]
    assert response.results[0].text == "canonical first evidence"
    assert response.results[0].source_location.display == "Page 1"
    assert response.results[0].similarity_score == 0.91
    assert response.diagnostics.status == "ok"


def test_threshold_and_context_limit_are_deterministic() -> None:
    active_settings = settings(RAG_SIMILARITY_THRESHOLD=0.8, RAG_MAX_CONTEXT_TOKENS=3)
    service = RetrievalService(
        active_settings,
        FakeEmbeddingService(),
        FakeChroma([candidate(CHUNK_ONE, 0.91, 0), candidate(CHUNK_TWO, 0.72, 1)]),
        FakeValidator([canonical(CHUNK_ONE, "one two three", 0, 1), canonical(CHUNK_TWO, "four five", 1, 2)]),
    )

    response = asyncio.run(service.retrieve(RetrievalRequest(query="query", document_ids=[DOC]), user()))

    assert [item.chunk_id for item in response.results] == [CHUNK_ONE]
    assert response.diagnostics.threshold_rejected_count == 1
    assert response.diagnostics.context_limited is False


def test_unauthorized_or_stale_candidates_never_become_results() -> None:
    active_settings = settings()
    service = RetrievalService(
        active_settings,
        FakeEmbeddingService(),
        FakeChroma([candidate(CHUNK_ONE, 0.91, 0), candidate(CHUNK_TWO, 0.90, 1)]),
        FakeValidator([canonical(CHUNK_ONE, "authorized", 0, 1)], rejected=[CHUNK_TWO]),
    )

    response = asyncio.run(service.retrieve(RetrievalRequest(query="query", document_ids=[DOC]), user()))

    assert [item.chunk_id for item in response.results] == [CHUNK_ONE]
    assert response.diagnostics.unauthorized_or_stale_count == 1
    assert response.diagnostics.partial is True


def test_empty_query_is_rejected() -> None:
    service = RetrievalService(settings(), FakeEmbeddingService(), FakeChroma([]), FakeValidator([]))

    with pytest.raises(RetrievalError) as error:
        asyncio.run(service.retrieve(RetrievalRequest.model_construct(query=" ", document_ids=[DOC]), user()))

    assert error.value.code == "EMPTY_QUERY"


def test_embedding_failure_is_safe() -> None:
    class FailingEmbedding(FakeEmbeddingService):
        def embed_texts(self, values: list[str]) -> list[list[float]]:
            from app.embeddings.errors import EmbeddingServiceError

            raise EmbeddingServiceError("OLLAMA_UNAVAILABLE", "unavailable", retryable=True)

    service = RetrievalService(settings(), FailingEmbedding(), FakeChroma([]), FakeValidator([]))

    with pytest.raises(RetrievalError) as error:
        asyncio.run(service.retrieve(RetrievalRequest(query="query", document_ids=[DOC]), user()))

    assert error.value.code == "OLLAMA_UNAVAILABLE"
    assert error.value.retryable is True
