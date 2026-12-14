from __future__ import annotations

import json
import re
import time

from pydantic import ValidationError

from app.config.settings import Settings, get_settings
from app.generation.errors import GenerationError
from app.integrations.ollama.generation import OllamaGenerationClient
from app.schemas.generation import AnswerResponse
from app.schemas.verification import (
    ClaimClassification,
    ConfidenceIndicators,
    ModelVerificationPayload,
    VerificationMetadata,
    VerificationSummary,
    VerifiedClaimResult,
)
from app.verification.errors import VerificationError
from app.verification.prompt import VerificationPromptBuilder


_FENCED_JSON = re.compile(r"^```(?:json)?\s*([\s\S]*?)\s*```$", re.IGNORECASE)
_CLASS_SCORE: dict[str, float] = {
    "SUPPORTED": 1.0,
    "PARTIALLY_SUPPORTED": 0.5,
    "UNSUPPORTED": 0.0,
    "CONTRADICTED": 0.0,
    "INSUFFICIENT_EVIDENCE": 0.0,
}


class AnswerVerificationService:
    """Verifies Phase 06 claims and attaches transparent verification data."""

    def __init__(
        self,
        settings: Settings | None = None,
        client: OllamaGenerationClient | None = None,
        prompt_builder: VerificationPromptBuilder | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.client = client or OllamaGenerationClient(self.settings)
        self.prompt_builder = prompt_builder or VerificationPromptBuilder()

    def verify(self, answer: AnswerResponse) -> AnswerResponse:
        if not answer.citation_mappings:
            if answer.answer_status == "insufficient_evidence" or answer.insufficient_evidence:
                summary = self._deterministic_insufficient(answer, "The generated answer already abstained because validated evidence was unavailable.")
                return answer.model_copy(update={"verification": summary})
            raise VerificationError("EMPTY_CLAIMS", "The answer contains no claims to verify")

        if all(not mapping.evidence_ids for mapping in answer.citation_mappings):
            summary = self._deterministic_insufficient(answer, "No generated claim has an associated validated evidence citation.")
            return answer.model_copy(update={"verification": summary})

        prompt = self.prompt_builder.build(answer)
        started = time.perf_counter()
        try:
            transport = self.client.generate(
                prompt.messages,
                model=self.settings.verification_model,
                temperature=self.settings.verification_temperature,
                max_output_tokens=self.settings.verification_max_output_tokens,
            )
        except GenerationError as exc:
            raise VerificationError(exc.code, exc.message, retryable=exc.retryable) from exc
        elapsed_ms = int((time.perf_counter() - started) * 1000)
        payload = self._parse_model_output(transport.content)
        results = self._validate_and_map_reviews(payload, answer, prompt.claim_ids, prompt.allowed_evidence_by_claim)
        summary = self._build_summary(answer, results, transport.model, elapsed_ms, self.settings.verification_prompt_version)
        return answer.model_copy(update={"verification": summary})

    @staticmethod
    def _parse_model_output(content: str) -> ModelVerificationPayload:
        text = content.strip()
        fenced = _FENCED_JSON.match(text)
        if fenced:
            text = fenced.group(1).strip()
        try:
            value = json.loads(text)
            return ModelVerificationPayload.model_validate(value)
        except (json.JSONDecodeError, ValidationError, TypeError, ValueError) as exc:
            raise VerificationError("VERIFICATION_OUTPUT_INVALID", "The verification model returned invalid structured output") from exc

    @classmethod
    def _validate_and_map_reviews(
        cls,
        payload: ModelVerificationPayload,
        answer: AnswerResponse,
        expected_claim_ids: list[str],
        allowed_evidence_by_claim: dict[str, set[str]],
    ) -> list[VerifiedClaimResult]:
        reviews_by_id = {}
        for review in payload.reviews:
            if review.claim_id in reviews_by_id:
                raise VerificationError("INCOMPLETE_VERIFICATION", "A claim was reviewed more than once")
            reviews_by_id[review.claim_id] = review
        if set(reviews_by_id) != set(expected_claim_ids):
            raise VerificationError("INCOMPLETE_VERIFICATION", "The verification model did not review every claim exactly once")

        mappings_by_id = {mapping.claim_id: mapping for mapping in answer.citation_mappings}
        results: list[VerifiedClaimResult] = []
        for claim_id in expected_claim_ids:
            review = reviews_by_id[claim_id]
            allowed = allowed_evidence_by_claim[claim_id]
            supported_ids = cls._unique_ids(review.supported_evidence_ids, allowed)
            contradicting_ids = cls._unique_ids(review.contradicting_evidence_ids, allowed)
            cls._validate_classification(review.classification, supported_ids, contradicting_ids)
            mapping = mappings_by_id[claim_id]
            results.append(
                VerifiedClaimResult(
                    claim_id=claim_id,
                    claim_text=mapping.claim_text,
                    classification=review.classification,
                    evidence_ids=supported_ids,
                    contradicting_evidence_ids=contradicting_ids,
                    explanation=review.explanation,
                )
            )
        return results

    @staticmethod
    def _unique_ids(values: list[str], allowed: set[str]) -> list[str]:
        if any(value not in allowed for value in values):
            raise VerificationError("UNKNOWN_CITATION_ID", "The verification model returned an evidence ID outside the claim scope")
        if len(set(values)) != len(values):
            raise VerificationError("VERIFICATION_OUTPUT_INVALID", "The verification model returned duplicate evidence IDs")
        return values

    @staticmethod
    def _validate_classification(classification: ClaimClassification, supported_ids: list[str], contradicting_ids: list[str]) -> None:
        if classification in {"SUPPORTED", "PARTIALLY_SUPPORTED"} and not supported_ids:
            raise VerificationError("VERIFICATION_OUTPUT_INVALID", "A supported classification requires supporting evidence")
        if classification == "CONTRADICTED" and not contradicting_ids:
            raise VerificationError("VERIFICATION_OUTPUT_INVALID", "A contradicted classification requires contradictory evidence")
        if classification == "INSUFFICIENT_EVIDENCE" and (supported_ids or contradicting_ids):
            raise VerificationError("VERIFICATION_OUTPUT_INVALID", "Insufficient evidence cannot cite supporting or contradictory evidence")

    @classmethod
    def _build_summary(
        cls,
        answer: AnswerResponse,
        results: list[VerifiedClaimResult],
        model_identifier: str,
        latency_ms: int,
        prompt_version: str,
    ) -> VerificationSummary:
        references_by_id = {reference.evidence_id: reference for reference in answer.evidence_references}
        mapped_ids = [evidence_id for mapping in answer.citation_mappings for evidence_id in mapping.evidence_ids]
        unique_mapped_ids = list(dict.fromkeys(mapped_ids))
        retrieval_relevance = (
            sum(references_by_id[evidence_id].similarity_score for evidence_id in unique_mapped_ids) / len(unique_mapped_ids)
            if unique_mapped_ids
            else 0.0
        )
        claim_count = len(results)
        evidence_coverage = sum(1 for mapping in answer.citation_mappings if mapping.evidence_ids) / claim_count
        claim_support = sum(_CLASS_SCORE[result.classification] for result in results) / claim_count
        total_citations = len(mapped_ids)
        citation_validity = sum(1 for evidence_id in mapped_ids if evidence_id in references_by_id) / total_citations if total_citations else 0.0
        contradiction_free = 0.0 if any(result.classification == "CONTRADICTED" for result in results) else 1.0
        overall_score = round(
            0.20 * retrieval_relevance
            + 0.20 * evidence_coverage
            + 0.35 * claim_support
            + 0.15 * citation_validity
            + 0.10 * contradiction_free,
            4,
        )
        status = cls._overall_status(answer, results)
        return VerificationSummary(
            status=status,
            claims=results,
            confidence=ConfidenceIndicators(
                retrieval_relevance=round(retrieval_relevance, 4),
                evidence_coverage=round(evidence_coverage, 4),
                claim_support=round(claim_support, 4),
                citation_validity=round(citation_validity, 4),
                contradiction_free=contradiction_free,
                overall_score=overall_score,
            ),
            summary=cls._summary_text(status),
            metadata=VerificationMetadata(
                model_identifier=model_identifier,
                prompt_version=prompt_version,
                latency_ms=latency_ms,
            ),
        )

    @staticmethod
    def _overall_status(answer: AnswerResponse, results: list[VerifiedClaimResult]) -> str:
        classifications = [result.classification for result in results]
        if "CONTRADICTED" in classifications:
            return "CONTRADICTED"
        if all(value == "INSUFFICIENT_EVIDENCE" for value in classifications):
            return "INSUFFICIENT_EVIDENCE"
        if any(value == "UNSUPPORTED" for value in classifications):
            return "UNVERIFIED"
        if all(value == "SUPPORTED" for value in classifications) and not answer.insufficient_evidence:
            return "VERIFIED"
        if any(value in {"SUPPORTED", "PARTIALLY_SUPPORTED"} for value in classifications):
            return "PARTIALLY_VERIFIED"
        return "UNVERIFIED"

    @staticmethod
    def _summary_text(status: str) -> str:
        return {
            "VERIFIED": "All generated claims were supported by their mapped evidence; factual correctness is not established by this status.",
            "PARTIALLY_VERIFIED": "Some claims were supported, but the answer contains evidence gaps or partial support.",
            "UNVERIFIED": "The answer contains claims that were not adequately supported by the mapped evidence.",
            "CONTRADICTED": "At least one generated claim conflicts with its mapped evidence.",
            "INSUFFICIENT_EVIDENCE": "The selected evidence was insufficient to verify the generated claims.",
        }[status]

    def _deterministic_insufficient(self, answer: AnswerResponse, summary: str) -> VerificationSummary:
        return VerificationSummary(
            status="INSUFFICIENT_EVIDENCE",
            claims=[
                VerifiedClaimResult(
                    claim_id="C1",
                    claim_text=answer.answer,
                    classification="INSUFFICIENT_EVIDENCE",
                    explanation=summary,
                )
            ],
            confidence=ConfidenceIndicators(
                retrieval_relevance=0,
                evidence_coverage=0,
                claim_support=0,
                citation_validity=0,
                contradiction_free=1,
                overall_score=0,
            ),
            summary=summary,
            metadata=VerificationMetadata(
                model_identifier=self.settings.verification_model,
                prompt_version=self.settings.verification_prompt_version,
                latency_ms=0,
            ),
        )
