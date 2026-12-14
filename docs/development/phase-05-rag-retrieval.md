# Phase 05 — Advanced RAG Retrieval

## Scope

This phase implements dense semantic retrieval over the Phase 04 ChromaDB
index and canonical PostgreSQL validation. It does not generate answers,
verify claims, calculate grounding, or implement chat UI. Those responsibilities
remain in later phases.

The security invariant is:

> ChromaDB is a derived search index. It is never an authorization source.

Every candidate returned from Chroma is revalidated against the authenticated
student's PostgreSQL-owned document, immutable version, and indexed chunk row.
Final text and source locations are loaded from PostgreSQL, not trusted from
Chroma metadata.

## Retrieval workflow

```text
RetrievalRequest
  -> normalize Unicode/whitespace and validate scope
  -> embed normalized query with the Phase 04 Ollama service
  -> Chroma cosine-distance query with document/version filters
  -> convert distance to similarity ordering score (1 - distance)
  -> apply configurable similarity threshold
  -> PostgreSQL owner/document/version/index-status validation
  -> stable ranking and exact duplicate suppression
  -> retain distinct overlapping chunks
  -> deterministic context-size selection
  -> RetrievalResponse
```

The service requires at least one logical `document_id` in the request. A
conversation layer may resolve and pin those IDs and their versions before
calling retrieval. A client cannot provide an owner ID; the owner comes from
the validated backend principal.

## Components

- `app/retrieval/query.py`: Unicode normalization, whitespace normalization,
  empty-query and length checks.
- `app/retrieval/service.py`: orchestration, error mapping, canonical
  validation, ranking, deduplication and context selection.
- `app/integrations/chroma/client.py`: explicit local/remote client factory;
  remote mode validates the configured server heartbeat and never falls back to
  embedded mode.
- `app/integrations/chroma/repository.py`: Chroma query and derived metadata
  filters. It returns IDs, distances and scope metadata only.
- `app/repositories/documents.py`: Supabase/PostgREST canonical validation.
  It checks owner, non-deleted `ready` documents, related versions, and
  `index_status = indexed` chunks.
- `app/schemas/retrieval.py`: request, candidate, canonical evidence and
  diagnostic contracts.

## Configuration

All tuning is centralized in `app.config.settings.Settings` and can be
overridden by environment variables:

| Setting | Default | Meaning |
|---|---:|---|
| `RAG_DENSE_TOP_K` | `40` | Maximum Chroma candidates per query |
| `RAG_SIMILARITY_THRESHOLD` | `0.35` | Minimum normalized cosine similarity |
| `RAG_MAX_RETRIEVAL_RESULTS` | `10` | Maximum returned chunks |
| `RAG_MAX_CONTEXT_TOKENS` | `6000` | Approximate whitespace-token context budget |
| `RAG_MAX_QUERY_CHARS` | `10000` | Query length guard |
| `EMBEDDING_MODEL` | `nomic-embed-text:latest` | Same model used for indexing |
| `EMBEDDING_DIMENSION` | `768` | Same dimension used for indexing |
| `CHROMA_MODE` | `remote` | Windows backend client mode |
| `CHROMA_SERVER_HOST` | `localhost` | WSL Chroma server host |
| `CHROMA_SERVER_PORT` | `8001` | WSL Chroma server port |

The query uses `EmbeddingService.embed_texts`; there is no second embedding
implementation. Embedding failures and dimension mismatches stop retrieval
before any candidate can be returned.

## Result and score semantics

Each result contains:

- `query_id` — request correlation identifier.
- `document_id`, `document_version_id`, `chunk_id` — canonical identity.
- `text` and `source_location` — loaded from PostgreSQL after validation.
- `distance` — raw Chroma cosine distance.
- `similarity_score` — bounded ordering score derived from that distance.
- `retrieval_rank` — stable post-validation rank.
- `evidence_metadata` — canonical content hash and embedding identity.

`similarity_score` is not factual correctness, evidence coverage, groundedness,
or answer confidence. This phase intentionally exposes no confidence claim.

## PostgreSQL validation

The Supabase adapter applies these predicates:

1. `documents.owner_id` equals the authenticated subject.
2. `documents.deleted_at IS NULL` and `documents.status = 'ready'`.
3. Candidate versions belong to those documents.
4. Candidate chunk IDs belong to those versions.
5. `document_chunks.index_status = 'indexed'`.

Candidate identity, document ID, version ID, and requested scope are checked a
second time in the service. Missing, unauthorized, deleted, pending, stale, or
scope-mismatched candidates are discarded and reported only through safe
diagnostics. They never become evidence. A database or Supabase failure is a
structured retrieval error, not an empty successful answer.

## Ranking, duplicates and context

Candidates are filtered by threshold, then ordered by descending similarity,
document/version identity, chunk index, and chunk UUID. Exact duplicates are
removed only when document, version, content hash, and source location all
match. Identical text at different source locations remains traceable.

Overlapping page, slide, or paragraph ranges are counted for diagnostics but
retained. Overlap by itself is not proof of redundancy and must not erase
useful evidence. The final list is capped by result count and an approximate
whitespace-token budget; whole chunks are selected, never arbitrarily cut.

## Error behavior

Stable error codes include `EMPTY_QUERY`, `QUERY_TOO_LONG`, Ollama embedding
errors, `CHROMA_*` errors, and `SUPABASE_DOCUMENT_*` validation errors. The
service preserves retryability for transient Ollama, Chroma, and Supabase
failures. No-result responses are explicit (`diagnostics.status = no_results`)
and are distinct from unavailable dependencies. A response with some valid
results and rejected candidates is marked `partial`.

## API/service contract

The phase-level service accepts a `RetrievalRequest`:

```json
{
  "query": "What is virtual memory?",
  "document_ids": ["11111111-1111-4111-8111-111111111111"],
  "document_version_ids": [],
  "top_k": 40,
  "similarity_threshold": 0.35,
  "max_results": 10,
  "max_context_tokens": 6000
}
```

The response is `RetrievalResponse` with `query_id`, normalized query, a
validated `results` array, and `diagnostics`. There is no Phase 05 HTTP route;
the service is ready for the Phase 06 answer-generation orchestration to call.

## Index synchronization assumptions

Phase 04 uses deterministic `chunk:<chunk_uuid>` IDs and model/dimension-specific
collections. The Windows backend uses the remote Chroma HTTP client and the
Ubuntu WSL server owns the persistent data directory. PostgreSQL remains the expected source for chunk `content`,
`source_location`, `content_sha256`, embedding identity, and `index_status`.
Reconciliation must repair missing or stale Chroma rows before a version is
considered ready. Retrieval rejects rows that PostgreSQL no longer marks
indexed, so index drift cannot authorize stale evidence.

## Testing

From `backend/`:

```powershell
python -m pytest tests/unit/retrieval -q
python -m pytest -q
python -m compileall -q app
```

The retrieval unit tests mock Ollama/Chroma/PostgreSQL boundaries. Chroma
native integration tests may be blocked on Windows machines by Application
Control policy; that environment limitation must be reported rather than
worked around by weakening the repository.
