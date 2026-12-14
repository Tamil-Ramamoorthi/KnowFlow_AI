# Phase 04 – Embeddings & Vector Database

## Scope

Phase 04 converts the canonical chunks produced by Phase 03 into validated embeddings and a persistent ChromaDB index. PostgreSQL remains the future system of record for chunk text, ownership, processing state, and citations. ChromaDB is a derived retrieval index only.

This phase does not add document upload routes, authentication, PostgreSQL persistence, lexical retrieval, RAG context selection, or answer generation.

## Architecture

```text
DocumentChunk[]
    -> EmbeddingService
    -> OllamaEmbeddingClient (/api/embed)
    -> dimension/value validation
    -> VectorRecord[]
    -> DocumentIndexingService
    -> Chroma client factory
    -> ChromaRepository
    -> persistent model/dimension-specific collection
```

The main service boundaries are:

- `app.embeddings.service.EmbeddingService`: batches chunk text and associates validated vectors with chunk IDs.
- `app.integrations.ollama.embeddings.OllamaEmbeddingClient`: HTTP-only Ollama adapter with retries, timeouts, model checks, and safe logging.
- `app.integrations.chroma.client.create_chroma_client`: explicit local or remote client construction and connectivity validation. Remote mode uses `HttpClient`; local mode uses `PersistentClient` only when explicitly configured.
- `app.integrations.chroma.repository.ChromaRepository`: ChromaDB collection, metadata mapping, filtering, deletion, health checks, and index reads.
- `app.embeddings.indexing.DocumentIndexingService`: coordinates embedding and Chroma writes, stale-record cleanup, idempotency, and partial status reporting.

## Configuration

All settings are loaded through the existing Pydantic settings module. Defaults are suitable for local development:

| Environment variable | Default | Purpose |
|---|---|---|
| `OLLAMA_BASE_URL` | `http://127.0.0.1:11434` | Local Ollama HTTP service |
| `OLLAMA_TIMEOUT_SECONDS` | `60` | Per-request timeout |
| `EMBEDDING_MODEL` | `nomic-embed-text:latest` | Embedding-only model |
| `EMBEDDING_DIMENSION` | `768` | Required vector dimension |
| `EMBEDDING_BATCH_SIZE` | `32` | Texts per Ollama request |
| `EMBEDDING_MAX_RETRIES` | `3` | Retry count for transient failures |
| `EMBEDDING_RETRY_BASE_SECONDS` | `0.5` | Exponential backoff base |
| `CHROMA_MODE` | `remote` | `remote` for the WSL/server-backed backend; `local` only on an approved native-runtime environment |
| `CHROMA_SERVER_HOST` | `localhost` | Remote Chroma server host |
| `CHROMA_SERVER_PORT` | `8001` | Remote Chroma server port |
| `CHROMA_SERVER_SSL` | `false` | Enable HTTPS for the remote server |
| `CHROMA_PERSIST_DIRECTORY` | `.chroma` | Local persistent index directory, used only in explicit local mode |
| `CHROMA_COLLECTION_NAME` | `knowflow_chunks` | Collection base name |

The settings validator rejects llama models configured for embeddings. `llama3.2` is not used by this module.

## Ollama integration

The adapter calls:

```text
POST {OLLAMA_BASE_URL}/api/embed
{
  "model": "nomic-embed-text:latest",
  "input": ["chunk text 1", "chunk text 2"]
}
```

The response must contain one finite numeric vector per input. Every vector must have exactly `EMBEDDING_DIMENSION` values. Invalid JSON, missing vectors, non-finite values, count mismatches, and dimension mismatches fail the operation explicitly.

Transient timeouts, connection failures, HTTP 408, HTTP 429, and 5xx responses use bounded exponential retry. HTTP 404 becomes `OLLAMA_MODEL_UNAVAILABLE`; other 4xx responses are rejected without retry. Logs contain batch sizes and safe error codes, never chunk text, prompts, tokens, or secrets.

## Chroma collection and metadata

The effective collection name includes the configured model and dimension, for example:

```text
knowflow_chunks_nomic-embed-text_latest_d768
```

This prevents vectors from incompatible models or dimensions from being mixed. The collection uses cosine distance.

Each Chroma record uses the deterministic Phase 03 identifier:

```text
chunk:<document_chunks.chunk_id>
```

Stored document text and metadata include:

| Chroma field | Source |
|---|---|
| `id` | Stable chunk UUID with `chunk:` prefix |
| `document` | Canonical `DocumentChunk.text` |
| `embedding` | Ollama vector |
| `document_id` | Phase 03 chunk |
| `document_version_id` | Required Phase 03 document-version UUID |
| `chunk_id` | Phase 03 stable UUID |
| `chunk_index` | Phase 03 chunk index |
| `content_hash` | Phase 03 SHA-256 |
| `source_location_json` | Serialized page/slide/DOCX location |
| `embedding_model` | Configured Ollama model |
| `embedding_dimension` | Validated vector dimension |
| `schema_version` | Chroma metadata schema version |

`source_location_json` preserves the full Pydantic source-location object so later retrieval can map directly back to the PostgreSQL canonical chunk and original page/slide/section. `owner_id` is intentionally not stored as an authorization field in Chroma; ownership is always resolved and validated in PostgreSQL.

Chroma metadata filters are optimization filters, not authorization. Future retrieval must validate ownership and version scope in PostgreSQL after reading Chroma candidates.

## Indexing and idempotency

`DocumentIndexingService.index_document()` requires chunks from exactly one document/version, rejects missing version IDs, and rejects duplicate chunk IDs. Chroma records never use an empty or omitted `document_version_id`.

The workflow is:

1. Validate the input scope and IDs.
2. Generate all embeddings before writing any vectors.
3. Read existing IDs for the document/version.
4. Upsert records in configured batches.
5. Delete stale IDs only after all new batches succeed.
6. Return `status = indexed` only when every expected chunk is present and stale cleanup succeeds.

Repeated indexing of the same chunks is idempotent because Chroma upsert uses stable IDs. Reindexing with changed content produces new Phase 03 chunk IDs and removes stale IDs after successful completion. Changing the embedding model or dimension selects a separate collection; the old collection remains available for a controlled rebuild/decommission operation.

## Partial failure behavior

Embedding failures return `failed` with zero indexed chunks. Chroma failures return `partial` when writes have started and include expected, indexed, and failed counts. Newly written IDs that did not exist before the operation are cleaned up on failure where possible. The service never reports `indexed` for a partial batch.

The future PostgreSQL worker must persist this result into the document-version processing state and mark the version ready only after the result is `indexed` and the canonical chunk count matches.

## Repository operations

The repository supports:

- `upsert(records)` for batch writes;
- `list_ids(document_id, document_version_id)` for reconciliation;
- `get_by_document(...)` for document/version filtering and traceability;
- `delete_document(...)` and `delete_ids(...)` for deletion and stale cleanup;
- `health_check()` for Chroma heartbeat, collection count, model, and dimension status.

No answer retrieval or reranking is implemented here; those belong to Phase 05.

## Setup and manual commands

Install the backend and approved dependencies:

```powershell
cd C:\PROJECT\KnowFlow-AI\backend
python -m pip install -e ".[test]"
```

Ensure Ollama is running and the embedding model is installed:

```powershell
ollama serve
ollama pull nomic-embed-text:latest
```

Start the approved Ubuntu WSL Chroma server separately and keep its data
directory persistent:

```bash
source ~/knowflow-chroma/.venv/bin/activate
chroma run --path ~/knowflow-chroma/data --host 0.0.0.0 --port 8001
```

The Windows backend connects with `CHROMA_MODE=remote` and the server settings
shown above. The backend does not access the WSL data directory directly.

Run the backend tests:

```powershell
python -m pytest -q
```

Run the optional real Ollama test:

```powershell
$env:RUN_OLLAMA_INTEGRATION="1"
python -m pytest tests/integration/ollama -q
```

The local `.chroma` directory is derived state and is ignored by Git. It is not
used by the Windows backend in remote mode. If the remote data directory is
lost, Phase 04 can rebuild the collection from canonical PostgreSQL chunks in a
controlled reindex operation.

## Remote migration validation

The Windows backend is configured for remote Chroma HTTP mode and uses the
1.5.9 client release against the Ubuntu WSL 1.5.9 server. Remote integration
tests use isolated collections and do not perform a PostgreSQL production
reindex. Local `PersistentClient` mode remains available only when explicitly
selected on an environment where the native runtime is permitted.

## Validation status and limitation

The local Ollama integration passed with `nomic-embed-text:latest`. The
Windows backend now uses ChromaDB `1.5.9` remote HTTP mode. The original
Application Control failure was observed with the older `1.5.5` embedded
runtime; local mode remains explicit and is not selected by the Windows
backend.
