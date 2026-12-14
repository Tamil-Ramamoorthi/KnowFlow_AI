# KnowFlow AI RAG Pipeline

## Design goal

Retrieve evidence from the student's selected, version-pinned documents and produce an answer whose material claims can be traced to canonical chunks and source locations. Retrieval relevance, evidence coverage, claim groundedness, citation validity, and factual correctness remain separate measurements.

## Document ingestion

```text
Upload
 -> Validation
 -> Text Extraction
 -> Cleaning
 -> Generic Source-Location Mapping
 -> Page/Slide/Logical-Section Chunking
 -> PostgreSQL Chunk Storage
 -> Embedding
 -> Chroma Indexing
 -> Reconciliation
 -> Processing Completion
```

### Initial limits

- Maximum file size: 25 MB.
- Maximum pages/slides: 200.
- Accepted formats: PDF, DOCX, PPTX.
- OCR is optional and enabled centrally.

### Source-location representation

Chunks use `source_location jsonb`, not a PDF-only page field:

```json
{"type":"pdf_page","page_start":4,"page_end":5,"display":"Pages 4–5"}
{"type":"pptx_slide","slide_start":12,"slide_end":12,"display":"Slide 12"}
{"type":"docx_section_paragraph","section_path":["Chapter 2","Retrieval"],"paragraph_start":18,"paragraph_end":20,"table_index":null,"display":"Chapter 2 > Retrieval, paragraphs 18–20"}
```

PDF extraction preserves physical page numbers. PPTX extraction preserves slide numbers. DOCX extraction preserves heading/section hierarchy, paragraph ordinal ranges, and optional table indexes; it does not invent printed page numbers. The source location is validated against the extracted canonical chunk before a citation is stored.

### Chunking

Initial configuration:

| Parameter | Initial value | Configuration |
|---|---:|---|
| Target size | 350–600 tokens | `RAG_CHUNK_TARGET_TOKENS` |
| Overlap | 60–80 tokens | `RAG_CHUNK_OVERLAP_TOKENS` |
| Minimum | 80 tokens | `RAG_CHUNK_MIN_TOKENS` |
| Hard maximum | 900 tokens | `RAG_CHUNK_MAX_TOKENS` |
| Adjacent expansion | One adjacent chunk | `RAG_ADJACENT_CHUNKS_MAX` |

Split in this order: headings, paragraphs, lists, tables, then sentences. Do not cross a PDF page, PPTX slide, or DOCX logical section without recording both source endpoints. Preserve tables as atomic content where possible.

## Canonical metadata and Chroma metadata

PostgreSQL stores the authoritative chunk row:

```json
{
  "id":"uuid",
  "document_id":"uuid",
  "document_version_id":"uuid",
  "owner_id":"uuid",
  "chunk_index":12,
  "source_location":{"type":"pdf_page","page_start":4,"page_end":5,"display":"Pages 4–5"},
  "heading_path":["Chapter 2","Retrieval"],
  "content_sha256":"sha256",
  "embedding_model":"nomic-embed-text",
  "embedding_dimension":768,
  "index_status":"indexed"
}
```

Chroma stores the vector, duplicated text for retrieval, and filterable copies of `document_id`, `document_version_id`, `source_location_json`, `chunk_index`, content hash, embedding model, dimension, and schema version. `owner_id` is not stored as an authorization field in Chroma; Chroma metadata is derived from PostgreSQL and never becomes authoritative.

## Embeddings and index synchronization

The embedding adapter calls Ollama in batches and validates returned dimension against `EMBEDDING_DIMENSION` before any upsert. The initial expected dimension is 768. Incompatible model tags or dimensions use a new Chroma collection.

Deterministic Chroma ID:

```text
chunk:<document_chunks.id>
```

Synchronization protocol:

1. Insert canonical chunks as `index_status = 'pending'`.
2. Embed and upsert each deterministic Chroma ID.
3. Mark the PostgreSQL chunk indexed only after Chroma confirms the upsert.
4. Verify expected count, model, dimension, metadata, and sample retrievals.
5. Mark the document version ready only after all required chunks pass.
6. On partial failure, delete/quarantine the version's Chroma records and retry.
7. Reconciliation compares PostgreSQL expected IDs with Chroma IDs and repairs drift.

## Question answering

```text
Question
 -> Query Preprocessing
 -> Dense Retrieval
 -> Lexical Retrieval
 -> RRF Fusion
 -> Deduplication
 -> Structural Reranking
 -> Context Selection
 -> LLM Generation
 -> Citation Validation
 -> Claim Verification
 -> Grounding Decision
 -> Final Response or Abstention
```

### Version-aware retrieval

Conversation scope stores logical `document_id` plus a pinned `document_version_id`. At request time:

1. Validate conversation ownership.
2. Load pinned version scope from PostgreSQL.
3. Reject client-supplied versions that are not owned, selected, or related to the logical document.
4. Apply `owner_id`, `document_id`, and `document_version_id` filters to Chroma.
5. Apply the equivalent ownership/version predicates to PostgreSQL lexical search.
6. Revalidate every candidate chunk in PostgreSQL before evidence selection.

New uploads do not silently alter an existing conversation's retrieval scope.

### Hybrid retrieval

- Dense candidates: Chroma top 40.
- Lexical candidates: PostgreSQL full-text top 40.
- Fused candidates: up to 60.
- Final normal context: 6–10 chunks.
- Final Think Mode context: 12–16 chunks.
- Context budget: 6,000–10,000 tokens.
- RRF constant: 60.

```text
RRF(chunk) = 1 / (k + dense_rank) + 1 / (k + lexical_rank)
```

RRF is an ordering signal, not confidence. Structural reranking may consider exact phrases, heading matches, page/slide proximity, content type, and selected-document priority. A cross-encoder is deferred unless evaluation demonstrates a material gain.

### Deduplication

- Exact duplicates use `content_sha256`.
- Overlapping adjacent chunks receive a duplicate penalty.
- Identical text on different pages remains separately traceable.
- Deduplication affects context selection, not canonical storage.

## Claim-level evidence mapping

Generation returns a draft answer and material claims. The backend persists:

1. `message_claims` for each claim.
2. `message_citations` for validated source chunks.
3. `message_claim_citations` to map each claim to one or more citations.

Each claim is classified as `supported`, `partial`, `unsupported`, or `contradicted`. A citation must resolve to a selected chunk and its stored `source_location`. A message is not considered fully grounded merely because it contains a citation; the cited chunk must support the individual claim.

## Evidence selection and abstention

The system must:

- Answer normally when material claims have direct evidence and valid citations.
- Answer with qualifications when evidence supports most claims but interpretation or minor gaps remain.
- Remove or rewrite unsupported claims.
- Abstain when retrieval is empty, evidence is unrelated, citations are invalid, or contradictions cannot be resolved.

Grounding categories:

| Category | Meaning |
|---|---|
| High | Material claims supported, citations valid, no material contradiction |
| Moderate | Most claims supported with minor gaps or qualified interpretation |
| Low | Relevant evidence exists but material unsupported claims remain |
| Insufficient evidence | No adequate support or unresolved contradiction; answer abstains |

Grounding is not factual correctness. A source document may be outdated or wrong even when the answer is perfectly grounded in it.

## Prompt and citation protocol

The prompt separates system policy, user question, untrusted retrieved evidence, and output contract. The model may cite only backend-issued labels such as `C1` and `C2`. The backend rejects fabricated labels, out-of-scope chunks, mismatched source locations, and citations whose PostgreSQL ownership check fails.

## Failure recovery

- Transient storage, Ollama, and Chroma failures are retried by the worker queue.
- Parser and validation failures become terminal/dead-letter failures.
- Context overflow triggers deterministic pruning, not arbitrary model truncation.
- Missing Chroma records trigger reconciliation or an unavailable-index response.
- A retrieval or verification failure never becomes an unsupported confident answer.
