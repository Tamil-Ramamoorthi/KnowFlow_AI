from __future__ import annotations

import os
from uuid import UUID, uuid4

import pytest

from app.config.settings import Settings
from app.integrations.chroma.client import ChromaClientError, create_chroma_client
from app.integrations.chroma.repository import ChromaRepository, ChromaRepositoryError
from app.schemas.documents import SourceLocation
from app.schemas.embeddings import VectorRecord


pytestmark = pytest.mark.chroma

DOC_ONE = UUID("11111111-1111-4111-8111-111111111111")
DOC_TWO = UUID("22222222-2222-4222-8222-222222222222")
VERSION = UUID("33333333-3333-4333-8333-333333333333")


def _settings(collection_name: str | None = None, **overrides: object) -> Settings:
    values: dict[str, object] = {
        "_env_file": None,
        "CHROMA_MODE": "remote",
        "CHROMA_SERVER_HOST": os.getenv("CHROMA_SERVER_HOST", "localhost"),
        "CHROMA_SERVER_PORT": int(os.getenv("CHROMA_SERVER_PORT", "8001")),
        "CHROMA_SERVER_SSL": False,
        "CHROMA_COLLECTION_NAME": collection_name or f"knowflow_http_test_{uuid4().hex[:8]}",
        "EMBEDDING_MODEL": "nomic-embed-text:latest",
        "EMBEDDING_DIMENSION": 768,
    }
    values.update(overrides)
    return Settings(**values)


@pytest.fixture
def remote_repository():
    if os.getenv("RUN_CHROMA_INTEGRATION") != "1":
        pytest.skip("Set RUN_CHROMA_INTEGRATION=1 to run remote Chroma integration tests")

    settings = _settings()
    client = create_chroma_client(settings)
    collection_name = ChromaRepository._collection_name(settings)
    repository: ChromaRepository | None = None
    try:
        repository = ChromaRepository(settings, client=client)
        yield repository
    finally:
        try:
            client.delete_collection(collection_name)
        except Exception:
            if repository is not None:
                pytest.fail("Remote Chroma integration cleanup failed")


def _record(document_id: UUID, chunk_id: UUID, index: int, value: float) -> VectorRecord:
    return VectorRecord(
        chunk_id=chunk_id,
        document_id=document_id,
        document_version_id=VERSION,
        chunk_index=index,
        text=f"synthetic remote evidence {index}",
        content_hash=f"{index + 1:064x}",
        source_location=SourceLocation(
            type="pdf_page",
            page_start=index + 1,
            page_end=index + 1,
            display=f"Page {index + 1}",
        ),
        embedding=[value] + [0.001] * 767,
        embedding_model="nomic-embed-text:latest",
        embedding_dimension=768,
    )


def test_remote_collection_and_metadata_contract(remote_repository: ChromaRepository) -> None:
    repository = remote_repository
    assert repository.client.heartbeat() > 0
    assert repository.collection.name == repository.collection_name
    assert repository.collection_name.endswith("_d768")
    assert repository.collection.metadata == {
        "embedding_model": "nomic-embed-text:latest",
        "embedding_dimension": 768,
        "schema_version": "1",
        "hnsw:space": "cosine",
    }


def test_remote_upsert_query_filters_and_stable_ids(remote_repository: ChromaRepository) -> None:
    repository = remote_repository
    first = _record(DOC_ONE, UUID("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"), 0, 1.0)
    second = _record(DOC_TWO, UUID("bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"), 0, 0.5)

    repository.upsert([first, second])
    repository.upsert([first])

    assert repository.collection.count() == 2
    assert repository.list_ids(DOC_ONE, VERSION) == [repository.chroma_id(first.chunk_id)]
    records = repository.get_by_document(DOC_ONE, VERSION)
    assert records[0].chunk_id == first.chunk_id
    assert records[0].source_location.display == "Page 1"
    assert records[0].embedding_dimension == 768

    candidates = repository.query(
        first.embedding,
        top_k=2,
        document_ids=[DOC_ONE],
        document_version_ids=[VERSION],
    )
    assert [candidate.chunk_id for candidate in candidates] == [first.chunk_id]
    assert abs(candidates[0].distance) < 0.001


def test_remote_stale_deletion_and_document_deletion(remote_repository: ChromaRepository) -> None:
    repository = remote_repository
    first = _record(DOC_ONE, UUID("cccccccc-cccc-4ccc-8ccc-cccccccccccc"), 0, 1.0)
    second = _record(DOC_ONE, UUID("dddddddd-dddd-4ddd-8ddd-dddddddddddd"), 1, 0.9)
    repository.upsert([first, second])

    repository.delete_ids([repository.chroma_id(second.chunk_id)])
    assert repository.list_ids(DOC_ONE, VERSION) == [repository.chroma_id(first.chunk_id)]
    assert repository.delete_document(DOC_ONE, VERSION) == 1
    assert repository.list_ids(DOC_ONE, VERSION) == []


def test_remote_client_reconstruction_preserves_collection(remote_repository: ChromaRepository) -> None:
    repository = remote_repository
    record = _record(DOC_ONE, UUID("eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee"), 0, 1.0)
    repository.upsert([record])

    settings = repository.settings
    second_repository = ChromaRepository(settings)
    assert second_repository.collection.count() == 1
    assert second_repository.get_by_document(DOC_ONE, VERSION)[0].chunk_id == record.chunk_id


def test_remote_connection_failure_is_explicit() -> None:
    settings = _settings(CHROMA_SERVER_PORT=65531)
    with pytest.raises(ChromaClientError) as error:
        create_chroma_client(settings)
    assert error.value.code == "CHROMA_SERVER_UNAVAILABLE"


def test_incompatible_remote_collection_is_rejected() -> None:
    if os.getenv("RUN_CHROMA_INTEGRATION") != "1":
        pytest.skip("Set RUN_CHROMA_INTEGRATION=1 to run remote Chroma integration tests")

    settings = _settings()
    client = create_chroma_client(settings)
    collection_name = ChromaRepository._collection_name(settings)
    client.create_collection(
        name=collection_name,
        metadata={
            "embedding_model": "different-model",
            "embedding_dimension": 768,
            "schema_version": "1",
            "hnsw:space": "cosine",
        },
    )
    try:
        with pytest.raises(ChromaRepositoryError) as error:
            ChromaRepository(settings, client=client)
        assert error.value.code == "CHROMA_MODEL_MISMATCH"
    finally:
        client.delete_collection(collection_name)
