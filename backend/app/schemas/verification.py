from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


ClaimClassification = Literal[
    "SUPPORTED",
    "PARTIALLY_SUPPORTED",
    "UNSUPPORTED",
    "CONTRADICTED",
    "INSUFFICIENT_EVIDENCE",
]

VerificationStatus = Literal[
    "VERIFIED",
    "PARTIALLY_VERIFIED",
    "UNVERIFIED",
    "CONTRADICTED",
    "INSUFFICIENT_EVIDENCE",
]


class ModelClaimReview(BaseModel):
    """Strict JSON shape returned by the verification model."""

    model_config = ConfigDict(extra="forbid")

    claim_id: str = Field(pattern=r"^C[1-9][0-9]*$")
    classification: ClaimClassification
    supported_evidence_ids: list[str] = Field(default_factory=list, max_length=30)
    contradicting_evidence_ids: list[str] = Field(default_factory=list, max_length=30)
    explanation: str = Field(min_length=1, max_length=2000)


class ModelVerificationPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reviews: list[ModelClaimReview] = Field(min_length=1, max_length=100)


class VerifiedClaimResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    claim_id: str = Field(pattern=r"^C[1-9][0-9]*$")
    claim_text: str = Field(min_length=1)
    classification: ClaimClassification
    evidence_ids: list[str] = Field(default_factory=list)
    contradicting_evidence_ids: list[str] = Field(default_factory=list)
    explanation: str = Field(min_length=1, max_length=2000)


class ConfidenceIndicators(BaseModel):
    model_config = ConfigDict(extra="forbid")

    retrieval_relevance: float = Field(ge=0, le=1)
    evidence_coverage: float = Field(ge=0, le=1)
    claim_support: float = Field(ge=0, le=1)
    citation_validity: float = Field(ge=0, le=1)
    contradiction_free: float = Field(ge=0, le=1)
    overall_score: float = Field(ge=0, le=1)
    score_is_not_probability: bool = True


class VerificationMetadata(BaseModel):
    model_config = ConfigDict(extra="forbid")

    model_identifier: str = Field(min_length=1, max_length=120)
    prompt_version: str = Field(min_length=1, max_length=40)
    latency_ms: int | None = Field(default=None, ge=0)


class VerificationSummary(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: VerificationStatus
    claims: list[VerifiedClaimResult] = Field(min_length=1)
    confidence: ConfidenceIndicators
    summary: str = Field(min_length=1, max_length=2000)
    factual_correctness_not_established: bool = True
    metadata: VerificationMetadata

