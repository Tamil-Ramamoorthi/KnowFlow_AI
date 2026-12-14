from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.documents import SourceLocation


class EmbeddingVector(BaseModel):
    model_config = ConfigDict(extra="forbid")

    chunk_id: UUID
    values: list[float] = Field(min_length=1)
    model: str = Field(min_length=1, max_length=120)
    dimension: int = Field(gt=0)


class VectorRecord(BaseModel):
    """Canonical chunk data plus the derived vector sent to ChromaDB."""

    model_config = ConfigDict(extra="forbid")

    chunk_id: UUID
    document_id: UUID
    document_version_id: UUID
    chunk_index: int = Field(ge=0)
    text: str = Field(min_length=1)
    content_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    source_location: SourceLocation
    embedding: list[float] = Field(min_length=1)
    embedding_model: str = Field(min_length=1, max_length=120)
    embedding_dimension: int = Field(gt=0)


class IndexingResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: str = Field(pattern=r"^(indexed|partial|failed)$")
    document_id: UUID
    document_version_id: UUID
    expected_chunks: int = Field(ge=0)
    indexed_chunks: int = Field(ge=0)
    failed_chunks: int = Field(ge=0)
    embedding_model: str
    embedding_dimension: int = Field(gt=0)
    error_code: str | None = None
    error_message: str | None = None


class ChromaHealth(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: str = Field(pattern=r"^(healthy|unhealthy)$")
    collection_name: str
    embedding_model: str
    embedding_dimension: int = Field(gt=0)
    record_count: int = Field(ge=0)
    error_code: str | None = None

