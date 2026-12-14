from __future__ import annotations

import json
import re
import time

from pydantic import ValidationError

from app.config.settings import Settings, get_settings
from app.generation.errors import GenerationError
from app.generation.prompt import EvidencePromptBuilder
from app.integrations.ollama.generation import OllamaGenerationClient
from app.schemas.generation import (
    AnswerResponse,
    ClaimCitationMapping,
    GenerationMetadata,
    ModelAnswerPayload,
    ModelClaim,
    RetrievalMetadata,
)
from app.schemas.retrieval import RetrievalResponse


_FENCED_JSON = re.compile(r"^```(?:json)?\s*([\s\S]*?)\s*```$", re.IGNORECASE)
_INLINE_EVIDENCE = re.compile(r"\[(E\d+)\]")
_SAFE_ABSTENTION = "I don't have enough validated evidence in the selected documents to answer that reliably."


class AnswerGenerationService:
    """Generates a structured, citation-mapped answer from validated evidence."""

    def __init__(
        self,
        settings: Settings | None = None,
        client: OllamaGenerationClient | None = None,
        prompt_builder: EvidencePromptBuilder | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.client = client or OllamaGenerationClient(self.settings)
        self.prompt_builder = prompt_builder or EvidencePromptBuilder()

    def generate(self, question: str, retrieval: RetrievalResponse) -> AnswerResponse:
        if not isinstance(question, str) or not question.strip():
            raise GenerationError("EMPTY_QUESTION", "Question must contain non-whitespace text")
        if not retrieval.results:
            return self._insufficient_response(retrieval)

        prompt = self.prompt_builder.build(question, retrieval)
        started = time.perf_counter()
        transport = self.client.generate(prompt.messages)
        elapsed_ms = int((time.perf_counter() - started) * 1000)
        payload = self._parse_model_output(transport.content)
        self._validate_inline_citations(payload.answer, {reference.evidence_id for reference in prompt.evidence_references})

        claims = payload.claims or [ModelClaim(text=payload.answer)]
        mappings: list[ClaimCitationMapping] = []
        references_by_id = {reference.evidence_id: reference for reference in prompt.evidence_references}
        has_cited_claim = False
        for index, claim in enumerate(claims, start=1):
            evidence_ids = list(dict.fromkeys(claim.evidence_ids))
            citations = [references_by_id[evidence_id] for evidence_id in evidence_ids]
            support_status = "cited_unverified" if citations else "unsupported"
            has_cited_claim = has_cited_claim or bool(citations)
            mappings.append(
                ClaimCitationMapping(
                    claim_id=f"C{index}",
                    claim_text=claim.text,
                    evidence_ids=evidence_ids,
                    citations=citations,
                    support_status=support_status,
                )
            )

        insufficient = payload.insufficient_evidence or any(mapping.support_status == "unsupported" for mapping in mappings)
        status = "generated_unverified" if has_cited_claim and not payload.insufficient_evidence else "insufficient_evidence"
        return AnswerResponse(
            query_id=retrieval.query_id,
            answer=payload.answer,
            answer_status=status,
            evidence_references=prompt.evidence_references,
            citation_mappings=mappings,
            insufficient_evidence=insufficient,
            model_identifier=transport.model,
            retrieval_metadata=self._retrieval_metadata(retrieval),
            generation_metadata=GenerationMetadata(
                model_identifier=transport.model,
                temperature=self.settings.llm_temperature,
                max_output_tokens=self.settings.llm_max_output_tokens,
                prompt_version=self.settings.llm_prompt_version,
                latency_ms=elapsed_ms,
            ),
        )

    def _insufficient_response(self, retrieval: RetrievalResponse) -> AnswerResponse:
        return AnswerResponse(
            query_id=retrieval.query_id,
            answer=_SAFE_ABSTENTION,
            answer_status="insufficient_evidence",
            evidence_references=[],
            citation_mappings=[],
            insufficient_evidence=True,
            model_identifier=self.settings.llm_model,
            retrieval_metadata=self._retrieval_metadata(retrieval),
            generation_metadata=GenerationMetadata(
                model_identifier=self.settings.llm_model,
                temperature=self.settings.llm_temperature,
                max_output_tokens=self.settings.llm_max_output_tokens,
                prompt_version=self.settings.llm_prompt_version,
                latency_ms=0,
            ),
        )

    @staticmethod
    def _retrieval_metadata(retrieval: RetrievalResponse) -> RetrievalMetadata:
        return RetrievalMetadata(
            query_id=retrieval.query_id,
            candidate_count=retrieval.diagnostics.candidate_count,
            returned_count=retrieval.diagnostics.returned_count,
            retrieval_status=retrieval.diagnostics.status,
        )

    @staticmethod
    def _parse_model_output(content: str) -> ModelAnswerPayload:
        text = content.strip()
        fenced = _FENCED_JSON.match(text)
        if fenced:
            text = fenced.group(1).strip()
        try:
            value = json.loads(text)
            return ModelAnswerPayload.model_validate(value)
        except (json.JSONDecodeError, ValidationError, TypeError, ValueError) as exc:
            raise GenerationError("MODEL_OUTPUT_INVALID", "The language model returned invalid structured output") from exc

    @staticmethod
    def _validate_inline_citations(answer: str, known_ids: set[str]) -> None:
        unknown = sorted({label for label in _INLINE_EVIDENCE.findall(answer) if label not in known_ids})
        if unknown:
            raise GenerationError("UNKNOWN_CITATION_ID", "The language model returned an unknown evidence citation")

