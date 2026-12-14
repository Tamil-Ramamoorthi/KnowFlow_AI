# ADR-008: Hybrid Retrieval with Reciprocal Rank Fusion

## Context

Academic questions may depend on semantic meaning, exact terminology, formulas, identifiers, or headings. A single retrieval method is insufficient.

## Decision

Retrieve dense candidates from Chroma and lexical candidates from PostgreSQL full-text search. Fuse rankings with Reciprocal Rank Fusion, then deduplicate and apply structural reranking.

## Alternatives

- Dense-only retrieval: can miss exact terms, numbers, or names.
- Lexical-only retrieval: can miss paraphrases and semantic relationships.
- Mandatory cross-encoder reranker: higher resource/dependency cost before baseline metrics justify it.

## Advantages

- Combines semantic and exact-match strengths.
- Does not require a new model dependency initially.
- Easy to evaluate and tune.

## Disadvantages

- Requires two retrieval paths and fusion tuning.
- RRF score is not a confidence score.

## Consequences

Retrieval thresholds and candidate counts remain configurable. A cross-encoder can be introduced later only if the evaluation dataset demonstrates a material gain.

