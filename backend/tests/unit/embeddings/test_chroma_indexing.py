from pathlib import Path
from uuid import NAMESPACE_URL, UUID, uuid5

import pytest
from pydantic import ValidationError

from app.config.settings import Settings
from app.embeddings.indexing import DocumentIndexingService
from app.integrations.chroma.repository import ChromaRepository, ChromaRepositoryError
from app.schemas.documents import DocumentChunk, SourceLocation
from app.schemas.embeddings import EmbeddingVector, VectorRecord


DOC_ONE = UUID("11111111-1111-4111-8111-111111111111")
DOC_TWO = UUID("22222222-2222-4222-8222-222222222222")
VERSION = UUID("33333333-3333-4333-8333-333333333333")
CHUNK_ID = UUID("44444444-4444-4444-8444-444444444444")


def settings(path: Path, **overrides: object) -> Settings:
    values: dict[str, object] = {
        "_env_file": None,
        "CHROMA_MODE": "local",
        "EMBEDDING_MODEL": "nomic-embed-text:latest",
        "EMBEDDING_DIMENSION": 3,
        "EMBEDDING_BATCH_SIZE": 2,
        "CHROMA_PERSIST_DIRECTORY": str(path),
    }
    values.update(overrides)
    return Settings(**values)


@pytest.fixture
def chroma_repository(tmp_path: Path):
    active_settings = settings(tmp_path)
    try:
        return active_settings, ChromaRepository(active_settings)
    except ImportError as exc:
        if "Application Control policy" in str(exc):
            pytest.skip("Chroma native Rust bindings are blocked by Windows Application Control")
        raise


def chunk(document_id: UUID, index: int, text: str, version_id: UUID = VERSION) -> DocumentChunk:
    return DocumentChunk(
        chunk_id=uuid5(NAMESPACE_URL, f"knowflow-test:{document_id}:{version_id}:{index}"),
        document_id=document_id,
        document_version_id=version_id,
        chunk_index=index,
        text=text,
        token_count=len(text.split()),
        content_sha256=(f"{index + 1:064x}")[-64:],
        source_location=SourceLocation(type="pdf_page", page_start=index + 1, page_end=index + 1, display=f"Page {index + 1}"),
    )


class FakeEmbeddingService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def embed_chunks(self, chunks: list[DocumentChunk]) -> list[EmbeddingVector]:
        return [
            EmbeddingVector(chunk_id=item.chunk_id, values=[float(item.chunk_index), 0.1, 0.2], model=self.settings.embedding_model, dimension=3)
            for item in chunks
        ]


def test_chroma_indexing_preserves_metadata_and_filters_by_document(chroma_repository):
    active_settings, repository = chroma_repository
    service = DocumentIndexingService(FakeEmbeddingService(active_settings), repository)

    result_one = service.index_document([chunk(DOC_ONE, 0, "one"), chunk(DOC_ONE, 1, "two")])
    service.index_document([chunk(DOC_TWO, 0, "other")])

    records = repository.get_by_document(DOC_ONE, VERSION)
    assert result_one.status == "indexed"
    assert len(records) == 2
    assert records[0].document_id == DOC_ONE
    assert records[0].source_location.display == "Page 1"
    assert records[0].content_hash == "0" * 63 + "1"
    assert len(repository.get_by_document(DOC_TWO, VERSION)) == 1


def test_duplicate_indexing_is_idempotent(chroma_repository):
    active_settings, repository = chroma_repository
    service = DocumentIndexingService(FakeEmbeddingService(active_settings), repository)
    chunks = [chunk(DOC_ONE, 0, "same")]

    assert service.index_document(chunks).status == "indexed"
    assert service.index_document(chunks).status == "indexed"
    assert len(repository.get_by_document(DOC_ONE, VERSION)) == 1


def test_reindex_removes_stale_chunks_and_delete_removes_document(chroma_repository):
    active_settings, repository = chroma_repository
    service = DocumentIndexingService(FakeEmbeddingService(active_settings), repository)
    service.index_document([chunk(DOC_ONE, 0, "old one"), chunk(DOC_ONE, 1, "old two")])

    service.index_document([chunk(DOC_ONE, 0, "new one")])
    assert [record.text for record in repository.get_by_document(DOC_ONE, VERSION)] == ["new one"]
    assert repository.delete_document(DOC_ONE, VERSION) == 1
    assert repository.get_by_document(DOC_ONE, VERSION) == []


class FailingRepository:
    def __init__(self) -> None:
        self.writes = 0
        self.deleted: list[str] = []

    @staticmethod
    def chroma_id(chunk_id: UUID) -> str:
        return f"chunk:{chunk_id}"

    def list_ids(self, document_id: UUID, document_version_id: UUID | None = None) -> list[str]:
        return []

    def upsert(self, records: list[object]) -> None:
        self.writes += 1
        if self.writes == 2:
            raise ChromaRepositoryError("CHROMA_UPSERT_FAILED", "simulated failure")

    def delete_ids(self, ids: list[str]) -> None:
        self.deleted.extend(ids)


def test_partial_chroma_failure_is_not_reported_as_complete():
    active_settings = settings(Path(".chroma-test-failure"))
    repository = FailingRepository()
    service = DocumentIndexingService(FakeEmbeddingService(active_settings), repository, batch_size=1)  # type: ignore[arg-type]

    result = service.index_document([chunk(DOC_ONE, 0, "one"), chunk(DOC_ONE, 1, "two")])

    assert result.status == "partial"
    assert result.indexed_chunks == 1
    assert result.failed_chunks == 1
    assert len(repository.deleted) == 1


def test_vector_records_require_a_document_version_id():
    with pytest.raises(ValidationError):
        VectorRecord.model_validate(
            {
                "chunk_id": CHUNK_ID,
                "document_id": DOC_ONE,
                "chunk_index": 0,
                "text": "unversioned",
                "content_hash": "1" * 64,
                "source_location": {"type": "pdf_page", "page_start": 1, "page_end": 1, "display": "Page 1"},
                "embedding": [0.1, 0.2, 0.3],
                "embedding_model": "nomic-embed-text:latest",
                "embedding_dimension": 3,
            }
        )
