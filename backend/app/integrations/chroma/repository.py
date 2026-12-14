from __future__ import annotations

import json
import logging
import math
import re
from typing import Any
from uuid import UUID

from app.config.settings import Settings
from app.integrations.chroma.client import ChromaClientError, create_chroma_client
from app.schemas.embeddings import ChromaHealth, VectorRecord
from app.schemas.retrieval import ChromaQueryCandidate


logger = logging.getLogger(__name__)
_SCHEMA_VERSION = "1"


class ChromaRepositoryError(Exception):
    """Safe error raised by the ChromaDB adapter."""

    def __init__(self, code: str, message: str, *, retryable: bool = False) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.retryable = retryable


class ChromaRepository:
    """ChromaDB adapter for derived chunk vectors."""

    def __init__(self, settings: Settings, client: Any | None = None) -> None:
        self.settings = settings
        self.collection_name = self._collection_name(settings)
        try:
            self.client = create_chroma_client(settings, client=client)
            self.collection = self.client.get_or_create_collection(
                name=self.collection_name,
                metadata={
                    "embedding_model": settings.embedding_model,
                    "embedding_dimension": settings.embedding_dimension,
                    "schema_version": _SCHEMA_VERSION,
                    "hnsw:space": "cosine",
                },
            )
        except ChromaClientError as exc:
            raise ChromaRepositoryError(exc.code, exc.message, retryable=exc.retryable) from exc
        except Exception as exc:
            logger.exception("chroma_collection_initialization_failed", extra={"collection_name": self.collection_name})
            raise ChromaRepositoryError("CHROMA_INITIALIZATION_FAILED", "The vector collection could not be initialized", retryable=True) from exc
        self._validate_collection_metadata()

    def upsert(self, records: list[VectorRecord]) -> None:
        if not records:
            return
        ids = [self.chroma_id(record.chunk_id) for record in records]
        if len(ids) != len(set(ids)):
            raise ChromaRepositoryError("CHROMA_DUPLICATE_CHUNK_IDS", "A batch contains duplicate chunk identifiers")
        for record in records:
            self._validate_record(record)
        try:
            self.collection.upsert(
                ids=ids,
                embeddings=[record.embedding for record in records],
                documents=[record.text for record in records],
                metadatas=[self._metadata(record) for record in records],
            )
        except Exception as exc:
            logger.exception("chroma_upsert_failed", extra={"collection_name": self.collection_name, "batch_size": len(records)})
            raise ChromaRepositoryError("CHROMA_UPSERT_FAILED", "The vector batch could not be stored", retryable=True) from exc

    def list_ids(self, document_id: UUID, document_version_id: UUID | None = None) -> list[str]:
        try:
            result = self.collection.get(where=self._where(document_id, document_version_id), include=["metadatas"])
            return [str(value) for value in result.get("ids", [])]
        except Exception as exc:
            raise ChromaRepositoryError("CHROMA_READ_FAILED", "The vector index could not be read", retryable=True) from exc

    def get_by_document(self, document_id: UUID, document_version_id: UUID | None = None) -> list[VectorRecord]:
        try:
            result = self.collection.get(
                where=self._where(document_id, document_version_id),
                include=["documents", "embeddings", "metadatas"],
            )
            records = [self._record_from_result(result, index) for index in range(len(result.get("ids", [])))]
            return sorted(records, key=lambda record: record.chunk_index)
        except ChromaRepositoryError:
            raise
        except Exception as exc:
            raise ChromaRepositoryError("CHROMA_READ_FAILED", "The vector index could not be read", retryable=True) from exc

    def query(
        self,
        query_embedding: list[float],
        *,
        top_k: int,
        document_ids: list[UUID] | None = None,
        document_version_ids: list[UUID] | None = None,
    ) -> list[ChromaQueryCandidate]:
        """Return dense candidates; this method never makes an authorization decision."""
        if top_k <= 0:
            raise ChromaRepositoryError("CHROMA_INVALID_TOP_K", "top_k must be positive")
        if len(query_embedding) != self.settings.embedding_dimension:
            raise ChromaRepositoryError("CHROMA_DIMENSION_MISMATCH", "Query embedding dimension does not match configuration")
        if not all(math.isfinite(float(value)) for value in query_embedding):
            raise ChromaRepositoryError("CHROMA_INVALID_EMBEDDING", "Query embedding contains a non-finite value")
        try:
            kwargs: dict[str, Any] = {
                "query_embeddings": [query_embedding],
                "n_results": top_k,
                "include": ["metadatas", "distances"],
            }
            where = self._where_many(document_ids or [], document_version_ids or [])
            if where is not None:
                kwargs["where"] = where
            result = self.collection.query(**kwargs)
            ids = (result.get("ids") or [[]])[0]
            metadatas = (result.get("metadatas") or [[]])[0]
            distances = (result.get("distances") or [[]])[0]
            if not (len(ids) == len(metadatas) == len(distances)):
                raise ChromaRepositoryError("CHROMA_RESULT_MISMATCH", "Vector search returned inconsistent result lengths")
            candidates: list[ChromaQueryCandidate] = []
            for identifier, metadata, raw_distance in zip(ids, metadatas, distances, strict=True):
                if metadata is None:
                    raise ChromaRepositoryError("CHROMA_METADATA_MISSING", "A vector result is missing retrieval metadata")
                distance = float(raw_distance)
                if not math.isfinite(distance):
                    raise ChromaRepositoryError("CHROMA_INVALID_DISTANCE", "Vector search returned a non-finite distance")
                # The collection is configured for cosine distance. Similarity is an
                # ordering signal only, never a factual or grounding confidence.
                similarity = max(0.0, min(1.0, 1.0 - distance))
                chunk_value = metadata.get("chunk_id") or str(identifier).removeprefix("chunk:")
                candidates.append(
                    ChromaQueryCandidate(
                        chunk_id=UUID(str(chunk_value)),
                        document_id=UUID(str(metadata["document_id"])),
                        document_version_id=UUID(str(metadata["document_version_id"])),
                        chunk_index=int(metadata["chunk_index"]),
                        distance=distance,
                        similarity_score=similarity,
                    )
                )
            return candidates
        except ChromaRepositoryError:
            raise
        except Exception as exc:
            logger.exception("chroma_query_failed", extra={"collection_name": self.collection_name, "top_k": top_k})
            raise ChromaRepositoryError("CHROMA_QUERY_FAILED", "The vector index could not be queried", retryable=True) from exc

    def delete_document(self, document_id: UUID, document_version_id: UUID | None = None) -> int:
        ids = self.list_ids(document_id, document_version_id)
        self.delete_ids(ids)
        return len(ids)

    def delete_ids(self, ids: list[str]) -> None:
        if not ids:
            return
        try:
            self.collection.delete(ids=ids)
        except Exception as exc:
            raise ChromaRepositoryError("CHROMA_DELETE_FAILED", "The vector records could not be deleted", retryable=True) from exc

    def health_check(self) -> ChromaHealth:
        try:
            self.client.heartbeat()
            count = int(self.collection.count())
            return ChromaHealth(
                status="healthy",
                collection_name=self.collection_name,
                embedding_model=self.settings.embedding_model,
                embedding_dimension=self.settings.embedding_dimension,
                record_count=count,
            )
        except Exception:
            logger.exception("chroma_health_check_failed", extra={"collection_name": self.collection_name})
            return ChromaHealth(
                status="unhealthy",
                collection_name=self.collection_name,
                embedding_model=self.settings.embedding_model,
                embedding_dimension=self.settings.embedding_dimension,
                record_count=0,
                error_code="CHROMA_UNAVAILABLE",
            )

    @staticmethod
    def chroma_id(chunk_id: UUID) -> str:
        return f"chunk:{chunk_id}"

    @staticmethod
    def _collection_name(settings: Settings) -> str:
        model_slug = re.sub(r"[^a-zA-Z0-9_-]", "_", settings.embedding_model).lower()
        return f"{settings.chroma_collection_name}_{model_slug}_d{settings.embedding_dimension}"[:63]

    def _validate_collection_metadata(self) -> None:
        actual_name = getattr(self.collection, "name", None)
        if actual_name is not None and str(actual_name) != self.collection_name:
            raise ChromaRepositoryError("CHROMA_COLLECTION_MISMATCH", "The vector collection name does not match configuration")
        metadata = self.collection.metadata or {}
        expected = {
            "embedding_model": self.settings.embedding_model,
            "embedding_dimension": self.settings.embedding_dimension,
            "schema_version": _SCHEMA_VERSION,
            "hnsw:space": "cosine",
        }
        if metadata.get("embedding_model") != expected["embedding_model"]:
            raise ChromaRepositoryError("CHROMA_MODEL_MISMATCH", "The vector collection uses a different embedding model")
        try:
            actual_dimension = int(metadata["embedding_dimension"])
        except (KeyError, TypeError, ValueError) as exc:
            raise ChromaRepositoryError("CHROMA_METADATA_INVALID", "The vector collection metadata is invalid", retryable=False) from exc
        if actual_dimension != expected["embedding_dimension"]:
            raise ChromaRepositoryError("CHROMA_DIMENSION_MISMATCH", "The vector collection uses a different embedding dimension")
        if metadata.get("schema_version") != expected["schema_version"]:
            raise ChromaRepositoryError("CHROMA_SCHEMA_MISMATCH", "The vector collection uses an incompatible metadata schema")
        if metadata.get("hnsw:space") != expected["hnsw:space"]:
            raise ChromaRepositoryError("CHROMA_DISTANCE_MISMATCH", "The vector collection is not configured for cosine distance")

    def _validate_record(self, record: VectorRecord) -> None:
        if record.embedding_model != self.settings.embedding_model:
            raise ChromaRepositoryError("CHROMA_MODEL_MISMATCH", "Vector model does not match the configured collection")
        if record.embedding_dimension != self.settings.embedding_dimension or len(record.embedding) != self.settings.embedding_dimension:
            raise ChromaRepositoryError("CHROMA_DIMENSION_MISMATCH", "Vector dimension does not match configuration")

    @staticmethod
    def _metadata(record: VectorRecord) -> dict[str, str | int]:
        return {
            "document_id": str(record.document_id),
            "document_version_id": str(record.document_version_id),
            "chunk_id": str(record.chunk_id),
            "chunk_index": record.chunk_index,
            "content_hash": record.content_hash,
            "source_location_json": json.dumps(record.source_location.model_dump(mode="json"), separators=(",", ":")),
            "embedding_model": record.embedding_model,
            "embedding_dimension": record.embedding_dimension,
            "schema_version": _SCHEMA_VERSION,
        }

    @staticmethod
    def _where(document_id: UUID, document_version_id: UUID | None) -> dict[str, Any]:
        predicates: list[dict[str, str]] = [{"document_id": str(document_id)}]
        if document_version_id is not None:
            predicates.append({"document_version_id": str(document_version_id)})
        return predicates[0] if len(predicates) == 1 else {"$and": predicates}

    @staticmethod
    def _where_many(document_ids: list[UUID], document_version_ids: list[UUID]) -> dict[str, Any] | None:
        predicates: list[dict[str, Any]] = []
        if document_ids:
            predicates.append({"document_id": {"$in": [str(value) for value in document_ids]}})
        if document_version_ids:
            predicates.append({"document_version_id": {"$in": [str(value) for value in document_version_ids]}})
        if not predicates:
            return None
        return predicates[0] if len(predicates) == 1 else {"$and": predicates}

    @staticmethod
    def _record_from_result(result: dict[str, Any], index: int) -> VectorRecord:
        metadata = result["metadatas"][index]
        if metadata is None:
            raise ChromaRepositoryError("CHROMA_METADATA_MISSING", "A vector record is missing retrieval metadata")
        embeddings = result.get("embeddings") if result.get("embeddings") is not None else []
        documents = result.get("documents") if result.get("documents") is not None else []
        return VectorRecord(
            chunk_id=UUID(str(metadata["chunk_id"])),
            document_id=UUID(str(metadata["document_id"])),
            document_version_id=UUID(str(metadata["document_version_id"])),
            chunk_index=int(metadata["chunk_index"]),
            text=str(documents[index]),
            content_hash=str(metadata["content_hash"]),
            source_location=json.loads(str(metadata["source_location_json"])),
            embedding=[float(value) for value in embeddings[index]],
            embedding_model=str(metadata["embedding_model"]),
            embedding_dimension=int(metadata["embedding_dimension"]),
        )
