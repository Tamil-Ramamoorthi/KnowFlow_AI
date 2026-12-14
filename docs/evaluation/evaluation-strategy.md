# KnowFlow AI Evaluation Strategy

## Evaluation objective

Measure whether KnowFlow AI retrieves the correct evidence, produces answers supported by that evidence, cites the correct pages, and abstains appropriately. The system must not claim universal accuracy.

## Dataset

Build a versioned internal dataset from representative academic material:

- Lecture notes.
- Textbooks.
- Slide decks.
- Definitions and formulas.
- Tables and lists.
- Multi-page explanations.
- Scanned pages when OCR is enabled.
- Questions whose answers are absent.
- Questions where documents contain conflicting statements.

Each case contains:

```text
case_id
document_version_ids
question
gold_evidence_chunk_ids
gold_page_ranges
reference_answer
requires_abstention
expected_grounding_class
notes
```

## Metrics

### Retrieval

- Precision@5 and Precision@10.
- Recall@5 and Recall@10.
- MRR.
- nDCG.
- Page-level retrieval accuracy.

### Context

- Context precision.
- Context recall.
- Irrelevant context rate.
- Duplicate context rate.
- Context token efficiency.

### Answer and evidence

- Answer correctness against reference answer.
- Claim-level groundedness.
- Citation precision.
- Citation recall.
- Citation page accuracy.
- Unsupported material claim rate.
- Contradiction rate.
- Abstention precision and recall.

## Grounding labels

Human or adjudicated labels use:

- High grounding: material claims directly supported and citations valid.
- Moderate grounding: mostly supported with minor inferential or citation gaps.
- Low grounding: relevant evidence exists but material unsupported claims remain.
- Insufficient evidence: no adequate support or unresolved conflict.

Grounding does not certify external factual correctness. A source may itself be outdated or incorrect.

## Initial acceptance targets

Targets are initial gates for the internal dataset and must be revisited after baseline measurements:

- Recall@10 >= 0.85.
- Citation validity >= 0.95.
- Citation page accuracy >= 0.90.
- Unsupported material claim rate < 0.10.
- Abstention precision >= 0.85.
- Zero cross-user retrieval in authorization tests.

## Test categories

1. Direct fact lookup.
2. Multi-chunk synthesis.
3. Page-specific question.
4. Table/list extraction.
5. Unanswerable question.
6. Contradictory source material.
7. Prompt injection text in a document.
8. Duplicate and overlapping chunks.
9. Multiple selected documents.
10. Stale document version versus current version.

## Evaluation process

1. Freeze dataset version.
2. Run ingestion and retrieval evaluation.
3. Run answer and verification evaluation.
4. Review failure samples manually.
5. Record configuration and model versions.
6. Publish metrics and known failure patterns.
7. Approve a change only when it does not regress critical security or citation behavior.

