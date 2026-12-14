from __future__ import annotations

from uuid import UUID

import pytest

from app.config.settings import Settings
from app.integrations.chroma.repository import ChromaRepository, ChromaRepositoryError


DOC = UUID("11111111-1111-4111-8111-111111111111")
VERSION = UUID("22222222-2222-4222-8222-222222222222")
CHUNK = UUID("33333333-3333-4333-8333-333333333333")


class FakeCollection:
    def query(self, **kwargs):
        self.kwargs = kwargs
        return {
            "ids": [[f"chunk:{CHUNK}"]],
            "metadatas": [[{
                "chunk_id": str(CHUNK),
                "document_id": str(DOC),
                "document_version_id": str(VERSION),
                "chunk_index": 4,
            }]],
            "distances": [[0.2]],
        }


def test_query_converts_cosine_distance_and_preserves_scope() -> None:
    settings = Settings(_env_file=None, EMBEDDING_MODEL="nomic-embed-text:latest", EMBEDDING_DIMENSION=3)
    repository = ChromaRepository.__new__(ChromaRepository)
    repository.settings = settings
    repository.collection_name = "test"
    repository.collection = FakeCollection()

    results = repository.query([0.1, 0.2, 0.3], top_k=4, document_ids=[DOC], document_version_ids=[VERSION])

    assert results[0].chunk_id == CHUNK
    assert results[0].distance == 0.2
    assert results[0].similarity_score == 0.8
    assert repository.collection.kwargs["where"] == {"$and": [{"document_id": {"$in": [str(DOC)]}}, {"document_version_id": {"$in": [str(VERSION)]}}]}


def test_query_rejects_legacy_unversioned_metadata() -> None:
    settings = Settings(_env_file=None, EMBEDDING_MODEL="nomic-embed-text:latest", EMBEDDING_DIMENSION=3)
    repository = ChromaRepository.__new__(ChromaRepository)
    repository.settings = settings
    repository.collection_name = "test"

    class LegacyCollection(FakeCollection):
        def query(self, **kwargs):
            result = super().query(**kwargs)
            del result["metadatas"][0][0]["document_version_id"]
            return result

    repository.collection = LegacyCollection()

    with pytest.raises(ChromaRepositoryError) as error:
        repository.query([0.1, 0.2, 0.3], top_k=1)
    assert error.value.code == "CHROMA_QUERY_FAILED"

