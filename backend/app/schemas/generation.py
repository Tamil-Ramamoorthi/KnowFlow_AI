from __future__ import annotations

from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.documents import SourceLocation
from app.schemas.verification import VerificationSummary


class ModelClaim(BaseModel):
    """The limited JSON claim shape requested from the model."""

    model_config = ConfigDict(extra="forbid")

    text: str = Field(min_length=1, max_length=4000)
    evidence_ids: list[str] = Field(default_factory=list, max_length=30)

    @field_validator("evidence_ids")
    @classmethod
    def evidence_ids_are_labels(cls, values: list[str]) -> list[str]:
        if any(not value.startswith("E") or not value[1:].isdigit() for value in values):
            raise ValueError("evidence_ids must use labels such as E1")
        return values


class ModelAnswerPayload(BaseModel):
    """Strict model output. It is not treated as a verification report."""

    model_config = ConfigDict(extra="forbid")

    answer: str = Field(min_length=1, max_length=20000)
    claims: list[ModelClaim] = Field(default_factory=list, max_length=100)
    insufficient_evidence: bool = False


class EvidenceReference(BaseModel):
    model_config = ConfigDict(extra="forbid")

    evidence_id: str = Field(pattern=r"^E[1-9][0-9]*$")
    document_id: UUID
    document_version_id: UUID
    chunk_id: UUID
    source_location: SourceLocation
    supporting_evidence_text: str = Field(min_length=1)
    similarity_score: float = Field(ge=0, le=1)


class ClaimCitationMapping(BaseModel):
    model_config = ConfigDict(extra="forbid")

    claim_id: str = Field(pattern=r"^C[1-9][0-9]*$")
    claim_text: str = Field(min_length=1)
    evidence_ids: list[str] = Field(default_factory=list)
    citations: list[EvidenceReference] = Field(default_factory=list)
    support_status: Literal["cited_unverified", "unsupported"]


class RetrievalMetadata(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query_id: UUID
    candidate_count: int = Field(ge=0)
    returned_count: int = Field(ge=0)
    retrieval_status: Literal["ok", "no_results", "partial"]
    similarity_scores_are_not_confidence: bool = True


class GenerationMetadata(BaseModel):
    model_config = ConfigDict(extra="forbid")

    model_identifier: str = Field(min_length=1, max_length=120)
    temperature: float = Field(ge=0, le=2)
    max_output_tokens: int = Field(gt=0)
    prompt_version: str = Field(min_length=1, max_length=40)
    latency_ms: int | None = Field(default=None, ge=0)


class AnswerResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query_id: UUID
    answer: str = Field(min_length=1)
    answer_status: Literal["generated_unverified", "insufficient_evidence"]
    evidence_references: list[EvidenceReference] = Field(default_factory=list)
    citation_mappings: list[ClaimCitationMapping] = Field(default_factory=list)
    insufficient_evidence: bool
    model_identifier: str = Field(min_length=1, max_length=120)
    retrieval_metadata: RetrievalMetadata
    generation_metadata: GenerationMetadata
    verification: VerificationSummary | None = None
