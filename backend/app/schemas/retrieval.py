from __future__ import annotations

from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.schemas.documents import SourceLocation


class RetrievalRequest(BaseModel):
    """A retrieval request scoped to explicitly selected logical documents."""

    model_config = ConfigDict(extra="forbid")

    query: str = Field(min_length=1, max_length=50000)
    document_ids: list[UUID] = Field(min_length=1, max_length=100)
    document_version_ids: list[UUID] = Field(default_factory=list, max_length=100)
    top_k: int | None = Field(default=None, gt=0, le=200)
    similarity_threshold: float | None = Field(default=None, ge=0, le=1)
    max_results: int | None = Field(default=None, gt=0, le=50)
    max_context_tokens: int | None = Field(default=None, gt=0, le=32000)

    @field_validator("query")
    @classmethod
    def query_must_contain_text(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("query must contain non-whitespace text")
        return value

    @model_validator(mode="after")
    def reject_duplicate_scopes(self) -> "RetrievalRequest":
        if len(set(self.document_ids)) != len(self.document_ids):
            raise ValueError("document_ids must not contain duplicates")
        if len(set(self.document_version_ids)) != len(self.document_version_ids):
            raise ValueError("document_version_ids must not contain duplicates")
        return self


class ChromaQueryCandidate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    chunk_id: UUID
    document_id: UUID
    document_version_id: UUID
    chunk_index: int = Field(ge=0)
    distance: float
    similarity_score: float = Field(ge=0, le=1)


class CanonicalChunkRecord(BaseModel):
    """PostgreSQL-authoritative chunk data returned after authorization checks."""

    model_config = ConfigDict(extra="forbid")

    chunk_id: UUID
    document_id: UUID
    document_version_id: UUID
    chunk_index: int = Field(ge=0)
    text: str = Field(min_length=1)
    content_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    source_location: SourceLocation
    embedding_model: str = Field(min_length=1, max_length=120)
    embedding_dimension: int = Field(gt=0)


class EvidenceMetadata(BaseModel):
    model_config = ConfigDict(extra="forbid")

    content_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    embedding_model: str = Field(min_length=1, max_length=120)
    embedding_dimension: int = Field(gt=0)
    canonical_source: str = "postgresql"
    authorization_validated: bool = True


class RetrievedChunk(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query_id: UUID
    document_id: UUID
    document_version_id: UUID
    chunk_id: UUID
    text: str = Field(min_length=1)
    distance: float
    similarity_score: float = Field(ge=0, le=1)
    source_location: SourceLocation
    retrieval_rank: int = Field(gt=0)
    evidence_metadata: EvidenceMetadata


class RetrievalDiagnostics(BaseModel):
    model_config = ConfigDict(extra="forbid")

    candidate_count: int = Field(ge=0)
    threshold_rejected_count: int = Field(ge=0)
    unauthorized_or_stale_count: int = Field(ge=0)
    exact_duplicate_count: int = Field(ge=0)
    overlap_count: int = Field(ge=0)
    returned_count: int = Field(ge=0)
    context_token_count: int = Field(ge=0)
    context_limited: bool = False
    partial: bool = False
    status: str = Field(pattern=r"^(ok|no_results|partial)$")
    warnings: list[str] = Field(default_factory=list)


class RetrievalResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query_id: UUID = Field(default_factory=uuid4)
    normalized_query: str = Field(min_length=1)
    results: list[RetrievedChunk] = Field(default_factory=list)
    diagnostics: RetrievalDiagnostics


class CanonicalValidationResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    chunks: list[CanonicalChunkRecord] = Field(default_factory=list)
    rejected_chunk_ids: list[UUID] = Field(default_factory=list)
