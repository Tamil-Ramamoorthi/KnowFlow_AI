# KnowFlow AI Data Flow

## Authentication flow

```mermaid
sequenceDiagram
    participant B as Browser
    participant S as Supabase Auth
    participant G as Google OAuth
    participant A as FastAPI
    participant P as PostgreSQL

    B->>S: Start Google OAuth
    S->>G: Redirect to consent
    G-->>S: OAuth callback
    S-->>B: Access and refresh session
    B->>A: API request with access token
    A->>A: Validate issuer, audience, signature, expiry
    A->>P: User-scoped query
    P-->>A: Authorized result
    A-->>B: Response
```

## Document ingestion flow

```mermaid
sequenceDiagram
    participant B as Browser
    participant S as Supabase Storage
    participant A as FastAPI
    participant P as PostgreSQL
    participant W as Worker
    participant O as Ollama
    participant C as ChromaDB

    B->>A: Request upload intent
    A->>P: Create document/version ownership rows
    B->>S: Upload to private user-scoped path
    B->>A: Confirm upload and hash
    A->>P: Insert idempotent queued job
    W->>P: Claim job with SKIP LOCKED and lease
    W->>S: Read private source object
    W->>W: Validate, extract, clean, map generic source locations, chunk
    W->>P: Persist canonical chunks as pending
    W->>O: Batch embedding request
    O-->>W: Embedding vectors
    W->>C: Upsert deterministic chunk IDs and derived metadata
    W->>P: Mark chunks indexed and version ready
    W-->>B: Status available through polling/realtime
```

## Worker claim and recovery flow

```mermaid
sequenceDiagram
    participant W as Worker
    participant P as PostgreSQL
    participant R as Reaper

    W->>P: Begin claim transaction
    W->>P: SELECT eligible job FOR UPDATE SKIP LOCKED
    W->>P: Set running, worker_id, lease, heartbeat, attempt_count + 1
    W->>P: Commit claim
    loop Every heartbeat interval
        W->>P: Extend lease and update heartbeat
    end
    alt Success
        W->>P: Mark succeeded and finished
    else Retryable failure
        W->>P: Set retryable_failed and next available_at
    else Permanent/exhausted failure
        W->>P: Set dead_letter and finished
    end
    R->>P: Find running jobs with expired lease
    R->>P: Requeue if attempts remain, otherwise dead_letter
```

## Worker state transitions

```mermaid
stateDiagram-v2
    [*] --> queued
    queued --> running: atomic claim + lease
    running --> running: heartbeat
    running --> succeeded: processing + reconciliation pass
    running --> retryable_failed: transient error
    retryable_failed --> queued: backoff and attempts remain
    running --> queued: lease expires and reaper recovers
    running --> dead_letter: permanent error or max attempts
    queued --> cancelled: trusted cancellation
    running --> cancelled: cancellation acknowledged
    succeeded --> [*]
    dead_letter --> [*]
    cancelled --> [*]
```

Queue rules:

- `FOR UPDATE SKIP LOCKED` prevents competing workers from claiming the same row.
- A lease expires after the configured interval if the worker crashes or loses connectivity.
- Heartbeats extend the lease while work is active.
- Default maximum attempts is 5; retry delay is bounded exponential backoff with jitter.
- A deterministic idempotency key prevents duplicate active or completed jobs.
- A reaper recovers expired jobs without manual edits.

## Version-pinned conversation flow

```mermaid
sequenceDiagram
    participant B as Browser
    participant A as FastAPI
    participant P as PostgreSQL

    B->>A: Create conversation with document IDs
    A->>P: Validate document ownership and current_version_id
    A->>P: Insert conversation_documents with document + pinned version
    A-->>B: Conversation scope summary
    B->>A: Ask question
    A->>P: Load pinned version scope
    A->>A: Reject out-of-scope client version IDs
```

New document versions do not silently change an existing conversation. A future explicit refresh operation may update the pinned scope.

## Question-answering flow

```mermaid
sequenceDiagram
    participant B as Browser
    participant A as FastAPI
    participant P as PostgreSQL
    participant C as ChromaDB
    participant O as Ollama
    participant V as Verification service

    B->>A: Question, mode, conversation ID
    A->>P: Validate user and pinned scope
    A->>C: Dense retrieval with derived metadata filters
    A->>P: Lexical retrieval with ownership/version predicates
    A->>P: Revalidate candidate chunk IDs
    A->>A: RRF fusion, deduplication, reranking, context selection
    A->>O: Structured answer request with evidence labels
    O-->>A: Draft answer and claims
    A->>V: Validate claim/citation relationships
    V->>O: Optional claim verification request
    O-->>V: Verification judgments
    V-->>A: Grounding result and corrections
    A-->>B: Streaming answer, citations, grounding summary
    A->>P: Persist message, claims, citations, mappings, report
```

## Data ownership boundaries

| Data | System of record | Retrieval/display role |
|---|---|---|
| User identity | Supabase Auth | Identity and JWT subject |
| Profile | PostgreSQL | Student profile |
| Original files | Supabase private Storage | Source artifact |
| Document metadata/version | PostgreSQL | Lifecycle and ownership |
| Chunk text/source location | PostgreSQL | Citation and audit source |
| Embeddings | ChromaDB | Dense retrieval only |
| Lexical search vector | PostgreSQL | Hybrid retrieval |
| Message claims/citations | PostgreSQL | Claim-level evidence audit |
| Quiz answer keys | Private PostgreSQL schema/table | Trusted grading only |
| Learning records | PostgreSQL | Analytics and recommendations |

## Failure and recovery flow

- Upload validation failure: no processing job is created or the version becomes terminally failed.
- Extraction failure: record safe error code; retry only when transient.
- Ollama failure: retain queued/retryable state; do not mark ready.
- Chroma failure: retain canonical PostgreSQL chunks as pending; retry and reconcile.
- Worker crash: lease expiry allows the reaper to requeue or dead-letter.
- Reconciliation failure: retrieval remains unavailable for affected versions until vector/index integrity is restored.

