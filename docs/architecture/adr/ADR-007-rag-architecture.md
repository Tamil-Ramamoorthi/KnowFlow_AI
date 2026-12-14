# ADR-007: Evidence-Grounded RAG Pipeline

## Context

The product promise requires answers that are traceable to uploaded academic material rather than unsupported model completion.

## Decision

Use a page/slide/logical-section-aware ingestion pipeline and a question-answering pipeline with version-aware retrieval, context selection, structured generation, claim-level citation mappings, citation validation, and claim-level verification.

## Alternatives

- Prompt-only document stuffing: does not scale and weakens citation traceability.
- Fine-tuning: not appropriate for rapidly changing student documents or source citation.
- Unverified semantic search plus generation: insufficient for the accuracy requirement.

## Advantages

- Traceable evidence.
- Incremental document processing.
- Explicit abstention path.
- Evaluation at retrieval, claim, and citation levels.

## Disadvantages

- More latency and system complexity than direct generation.
- Verification can reject useful but weakly phrased answers.

## Consequences

No final answer is complete until citations and claim-to-citation relationships are validated. The system distinguishes retrieval relevance, evidence coverage, groundedness, citation validity, and external factual correctness. Insufficient evidence produces abstention or explicit qualification.
