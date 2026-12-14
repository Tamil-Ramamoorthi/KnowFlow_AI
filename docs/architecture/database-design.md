# KnowFlow AI Database Design

## Database principles

- Supabase PostgreSQL is canonical for ownership, document metadata, document versions, chunk text, citations, quiz state, and learning records.
- ChromaDB is a derived retrieval index and is never an authorization source.
- All application identifiers are UUIDs. All timestamps use UTC `timestamptz`.
- User-facing document deletion is a soft delete. A future hard-purge operation must be an ordered, trusted server-side workflow.
- A conversation and quiz pin document versions so retrieval and evidence remain reproducible.
- Student access is enforced by Supabase RLS, service-layer ownership checks, and final PostgreSQL validation.

## Identifier and source-location conventions

### Identifiers

- User ID: Supabase `auth.users.id`, copied as `profiles.id`.
- Application IDs: PostgreSQL-generated UUIDs.
- Chroma ID: `chunk:<document_chunks.id>`.
- Processing idempotency key: deterministic hash of job type, document version, content hash, and embedding space.

### Generic citation location

Every chunk and citation uses `source_location jsonb`, validated against an application schema:

```json
{
  "type": "pdf_page",
  "page_start": 4,
  "page_end": 5,
  "display": "Pages 4–5"
}
```

Supported forms:

```json
{"type":"pdf_page","page_start":4,"page_end":5,"display":"Pages 4–5"}
{"type":"pptx_slide","slide_start":12,"slide_end":12,"display":"Slide 12"}
{"type":"docx_section_paragraph","section_path":["Chapter 2","Retrieval"],"paragraph_start":18,"paragraph_end":20,"table_index":null,"display":"Chapter 2 > Retrieval, paragraphs 18–20"}
```

PDF citations are page-based. PPTX citations are slide-based. DOCX citations use logical section paths plus paragraph ranges; optional table indexes identify table content. DOCX does not receive invented printed page numbers unless a later rendered-pagination adapter is explicitly introduced.

## ERD

```mermaid
erDiagram
    AUTH_USERS ||--|| PROFILES : owns
    PROFILES ||--o{ DOCUMENTS : owns
    DOCUMENTS ||--o{ DOCUMENT_VERSIONS : has
    DOCUMENTS o|--|| DOCUMENT_VERSIONS : current_version
    DOCUMENT_VERSIONS ||--o{ DOCUMENT_PROCESSING_JOBS : queues
    DOCUMENT_VERSIONS ||--o{ DOCUMENT_CHUNKS : contains
    PROFILES ||--o{ CONVERSATIONS : owns
    CONVERSATIONS ||--o{ CONVERSATION_DOCUMENTS : scopes
    DOCUMENTS ||--o{ CONVERSATION_DOCUMENTS : selected
    DOCUMENT_VERSIONS ||--o{ CONVERSATION_DOCUMENTS : pins
    CONVERSATIONS ||--o{ MESSAGES : contains
    MESSAGES ||--o{ MESSAGE_CLAIMS : contains
    MESSAGES ||--o{ MESSAGE_CITATIONS : uses
    MESSAGE_CLAIMS ||--o{ MESSAGE_CLAIM_CITATIONS : maps
    MESSAGE_CITATIONS ||--o{ MESSAGE_CLAIM_CITATIONS : supports
    DOCUMENT_CHUNKS ||--o{ MESSAGE_CITATIONS : supports
    PROFILES ||--o{ QUIZ_SESSIONS : owns
    QUIZ_SESSIONS ||--o{ QUIZ_SESSION_DOCUMENTS : scopes
    DOCUMENT_VERSIONS ||--o{ QUIZ_SESSION_DOCUMENTS : selected
    QUIZ_SESSIONS ||--o{ QUIZ_QUESTIONS : contains
    QUIZ_QUESTIONS ||--|| QUIZ_QUESTION_ANSWER_KEYS : protected_key
    QUIZ_QUESTIONS ||--o{ QUIZ_QUESTION_CITATIONS : cites
    DOCUMENT_CHUNKS ||--o{ QUIZ_QUESTION_CITATIONS : supports
    QUIZ_QUESTIONS ||--o{ QUIZ_ATTEMPTS : receives
    PROFILES ||--o{ QUIZ_ATTEMPTS : makes
    PROFILES ||--o{ MIND_MAPS : owns
    PROFILES ||--o{ LEARNING_PROGRESS : tracks
    DOCUMENTS ||--o{ LEARNING_PROGRESS : contextualizes
```

## Deletion policy

Application-level deletion is soft deletion:

1. Set `documents.deleted_at` and `status = 'deleted'`.
2. Remove the document from normal retrieval scopes.
3. Revoke or stop issuing Storage signed URLs.
4. Keep immutable source metadata and citations for audit until a future purge policy is approved.

Hard purge is not a student operation. A trusted purge workflow must delete in dependency order: message claim mappings, message citations, quiz citation mappings, chunks, processing jobs, versions, conversation/quiz scope rows, Storage objects, and finally the logical document. Foreign keys that protect citation history use `ON DELETE RESTRICT`; dependent records must therefore be removed deliberately rather than accidentally.

## Tables and authorization relationships

### `profiles`

Purpose: one application profile for a Supabase Auth user.

Columns: `id uuid primary key references auth.users(id) on delete cascade`; `display_name text`; `avatar_url text`; `timezone text not null default 'UTC'`; `created_at timestamptz not null`; `updated_at timestamptz not null`.

Constraints/indexes: HTTPS check for `avatar_url` when present; primary key index.

Ownership: the profile owner is `id = auth.uid()`.

Deletion: Auth deletion cascades to the profile. The trusted purge workflow handles dependent application data.

### `documents`

Purpose: logical user-owned document.

Columns: `id uuid primary key`; `owner_id uuid not null references profiles(id) on delete cascade`; `title text not null`; `original_filename text not null`; `mime_type text not null`; `status text not null`; `current_version_id uuid`; `created_at timestamptz not null`; `updated_at timestamptz not null`; `deleted_at timestamptz`.

Foreign key clarification: `current_version_id` is a nullable direct FK to `document_versions(id) on delete set null`, created as `DEFERRABLE INITIALLY DEFERRED` because `document_versions.document_id` points back to `documents`. A same-document database trigger/check (and service validation) must reject a `current_version_id` whose `document_versions.document_id <> documents.id`; a single-column FK alone cannot express that parent relationship. A migration may add the direct FK after both tables exist and then add the same-document validation.

Constraints/indexes: MIME allowlist; status allowlist; `(owner_id, updated_at desc)`; `(owner_id, status)`; optional unique filename policy.

Ownership: direct through `owner_id`.

Deletion: application soft delete; hard delete only through trusted purge.

### `document_versions`

Purpose: immutable source snapshot and processing identity.

Columns: `id uuid primary key`; `document_id uuid not null references documents(id) on delete cascade`; `version_number integer not null`; `content_sha256 text not null`; `storage_bucket text not null`; `storage_path text not null`; `source_format text not null`; `byte_size bigint not null`; `page_count integer null`; `extraction_method text not null`; `created_by uuid references profiles(id) on delete set null`; `created_at timestamptz not null`. PDF/PPTX require a positive physical page/slide count; DOCX stores `NULL` because Phase 03 does not infer physical pagination.

Constraints/indexes: positive version/page/size checks; unique `(document_id, version_number)`; unique `(document_id, content_sha256)`; unique `(document_id, id)` for composite scope FKs; `(document_id, version_number desc)`.

Ownership: parent `documents.owner_id`.

Deletion: cascades from a hard-purged document; application never hard-deletes a version directly.

### `document_processing_jobs`

Purpose: durable queue, lease, retry, and processing audit record.

Columns: `id uuid primary key`; `document_version_id uuid not null references document_versions(id) on delete cascade`; `requested_by uuid references profiles(id) on delete set null`; `job_type text not null`; `idempotency_key text not null`; `status text not null`; `attempt_count integer not null default 0`; `max_attempts integer not null default 5`; `available_at timestamptz not null`; `worker_id text`; `locked_at timestamptz`; `lease_expires_at timestamptz`; `heartbeat_at timestamptz`; `error_code text`; `error_message text`; `created_at timestamptz not null`; `started_at timestamptz`; `finished_at timestamptz`.

Status values: `queued`, `running`, `succeeded`, `retryable_failed`, `dead_letter`, `cancelled`.

Constraints/indexes: unique `idempotency_key`; non-negative `attempt_count`; `attempt_count <= max_attempts`; `(status, available_at)`; `(status, lease_expires_at)`; `(document_version_id, job_type)`; partial unique index preventing more than one active job for the same version/job type.

Ownership: requested through the parent document version; `requested_by` is audit metadata, not the sole authorization source.

Deletion: cascades with the document version during trusted purge.

### `document_chunks`

Purpose: canonical extracted text, source location, search vector, and vector-index reference.

Columns: `id uuid primary key`; `document_version_id uuid not null references document_versions(id) on delete cascade`; `chunk_index integer not null`; `source_location jsonb not null`; `heading_path jsonb not null default '[]'`; `content text not null`; `content_sha256 text not null`; `token_count integer not null`; `embedding_model text not null`; `embedding_dimension integer not null`; `chroma_collection text not null`; `chroma_id text not null`; `search_vector tsvector`; `index_status text not null`; `created_at timestamptz not null`.

Constraints/indexes: unique `(document_version_id, chunk_index)`; unique `(chroma_collection, chroma_id)`; GIN index on `search_vector`; `(document_version_id, index_status)`; JSON schema validation for `source_location`; `chroma_id = 'chunk:' || id` enforced by service and reconciliation.

Ownership: parent document version -> document -> `owner_id`.

Deletion: cascades from version only during trusted purge; citations restrict deletion until purge order is satisfied.

### `conversations`

Purpose: user-owned conversation.

Columns: `id uuid primary key`; `owner_id uuid not null references profiles(id) on delete cascade`; `title text`; `created_at timestamptz not null`; `updated_at timestamptz not null`; `archived_at timestamptz`.

Indexes: `(owner_id, updated_at desc)`.

Ownership: direct through `owner_id`.

Deletion: cascades to scope rows and messages during trusted purge.

### `conversation_documents`

Purpose: document scope for a conversation with an explicit pinned version.

Columns: `conversation_id uuid not null references conversations(id) on delete cascade`; `document_id uuid not null references documents(id) on delete restrict`; `document_version_id uuid not null`; `created_at timestamptz not null`; primary key `(conversation_id, document_id)`.

Foreign keys: `(document_id, document_version_id) references document_versions(document_id, id) on delete restrict`. This guarantees the pinned version belongs to the selected logical document.

Version resolution: when a conversation is created from logical document IDs, the service reads `documents.current_version_id` in the same transaction, validates ownership, and inserts the resolved version. Existing conversations remain pinned when a newer document version is uploaded; an explicit refresh operation is required to change the scope.

Ownership: both the conversation and selected document must belong to `auth.uid()`.

### `messages`

Purpose: user and assistant message history.

Columns: `id uuid primary key`; `conversation_id uuid not null references conversations(id) on delete cascade`; `owner_id uuid not null references profiles(id) on delete cascade`; `role text not null`; `status text not null`; `content text not null`; `mode text`; `grounding_class text`; `grounding_score numeric`; `model_name text`; `verification_report jsonb`; `latency_ms integer`; `created_at timestamptz not null`.

Status values: `pending`, `completed`, `failed`, `cancelled`.

Constraints/indexes: role/mode/status/grounding allowlists; grounding score between 0 and 1; `(conversation_id, created_at)`; `(owner_id, created_at desc)`.

Ownership: parent conversation owner and denormalized `owner_id` must match.

Deletion: cascades with conversation deletion.

### `message_claims`

Purpose: claim-level representation of an assistant answer.

Columns: `id uuid primary key`; `message_id uuid not null references messages(id) on delete cascade`; `claim_index integer not null`; `claim_text text not null`; `claim_type text not null`; `support_status text not null`; `verification_reason text`; `created_at timestamptz not null`.

Constraints/indexes: unique `(message_id, claim_index)`; support status allowlist; `(message_id)`.

Ownership: parent message -> conversation owner.

### `message_citations`

Purpose: validated source citation used by an assistant message.

Columns: `id uuid primary key`; `message_id uuid not null references messages(id) on delete cascade`; `chunk_id uuid not null references document_chunks(id) on delete restrict`; `citation_label text not null`; `source_location jsonb not null`; `source_snapshot jsonb not null`; `quoted_text text`; `retrieval_score numeric`; `created_at timestamptz not null`.

Constraints/indexes: unique `(message_id, citation_label)`; JSON schema validation; `(message_id)`; `(chunk_id)`.

Ownership: parent message owner and cited chunk's parent document owner must match. The service validates both before insertion.

Deletion: message deletion cascades citations; chunk deletion is restricted while citations remain.

### `message_claim_citations`

Purpose: many-to-many claim-to-citation relationship.

Columns: `claim_id uuid not null references message_claims(id) on delete cascade`; `citation_id uuid not null references message_citations(id) on delete cascade`; `support_role text not null`; primary key `(claim_id, citation_id)`.

Constraints: the two records must belong to the same message, enforced by a composite relationship check in the service or a database trigger; support role is `primary` or `supporting`.

Ownership: inherited from the parent message.

### `quiz_sessions`

Purpose: generated quiz lifecycle and score summary.

Columns: `id uuid primary key`; `owner_id uuid not null references profiles(id) on delete cascade`; `title text not null`; `difficulty text not null`; `status text not null`; `question_count integer not null`; `score numeric`; `created_at timestamptz not null`; `completed_at timestamptz`.

Constraints/indexes: positive question count; score between 0 and 1; `(owner_id, created_at desc)`.

Ownership: direct through `owner_id`.

### `quiz_session_documents`

Purpose: normalized version-pinned document scope for a quiz.

Columns: `quiz_session_id uuid not null references quiz_sessions(id) on delete cascade`; `document_version_id uuid not null references document_versions(id) on delete restrict`; primary key `(quiz_session_id, document_version_id)`.

Ownership: quiz owner must own the parent document of every selected version.

### `quiz_questions`

Purpose: student-visible question content without answer keys.

Columns: `id uuid primary key`; `quiz_session_id uuid not null references quiz_sessions(id) on delete cascade`; `ordinal integer not null`; `question_type text not null`; `prompt text not null`; `options jsonb`; `difficulty text not null`; `created_at timestamptz not null`.

Constraints/indexes: unique `(quiz_session_id, ordinal)`; question-type and difficulty checks; `(quiz_session_id, ordinal)`.

Ownership: parent quiz session owner.

### `quiz_question_answer_keys`

Purpose: protected answer key and explanation.

Columns: `question_id uuid primary key references quiz_questions(id) on delete cascade`; `correct_answer jsonb not null`; `explanation text not null`; `created_at timestamptz not null`.

Security: place this table in a private schema or apply a policy with no student SELECT/INSERT/UPDATE/DELETE. Only the trusted generation/grading service may access it. The public quiz response never serializes this table before submission.

Ownership: inherited from the parent quiz session; no student direct access.

### `quiz_question_citations`

Purpose: evidence mapping for generated quiz questions.

Columns: `question_id uuid not null references quiz_questions(id) on delete cascade`; `chunk_id uuid not null references document_chunks(id) on delete restrict`; `citation_label text not null`; `source_location jsonb not null`; primary key `(question_id, chunk_id)`.

Ownership: parent quiz owner and cited chunk owner must match.

### `quiz_attempts`

Purpose: submitted student answers and grading results.

Columns: `id uuid primary key`; `owner_id uuid not null references profiles(id) on delete cascade`; `quiz_session_id uuid not null references quiz_sessions(id) on delete cascade`; `question_id uuid not null references quiz_questions(id) on delete restrict`; `selected_answer jsonb`; `is_correct boolean not null`; `response_time_ms integer`; `answered_at timestamptz not null`.

Constraints/indexes: non-negative response time; `(owner_id, answered_at desc)`; `(quiz_session_id)`; optional unique `(owner_id, question_id)` for one attempt per question.

Ownership: direct owner must equal the quiz session owner.

### `mind_maps`

Purpose: persisted React Flow-compatible learning map.

Columns: `id uuid primary key`; `owner_id uuid not null references profiles(id) on delete cascade`; `title text not null`; `root_topic text not null`; `nodes jsonb not null`; `edges jsonb not null`; `generation_status text not null`; `created_at timestamptz not null`; `updated_at timestamptz not null`.

Indexes: `(owner_id, updated_at desc)`.

Ownership: direct through `owner_id`.

### `learning_progress`

Purpose: topic-level learning state and recommendations.

Columns: `id uuid primary key`; `owner_id uuid not null references profiles(id) on delete cascade`; `topic_key text not null`; `document_id uuid references documents(id) on delete restrict`; `mastery_score numeric not null`; `quiz_attempts integer not null`; `correct_attempts integer not null`; `last_activity_at timestamptz not null`; `recommended_action text`; `updated_at timestamptz not null`.

Constraints/indexes: mastery score between 0 and 1; non-negative counters; correct attempts not greater than total; partial unique index `unique(owner_id, topic_key) where document_id is null`; partial unique index `unique(owner_id, topic_key, document_id) where document_id is not null`; `(owner_id, mastery_score)`.

Ownership: direct through `owner_id`; document context, when present, must belong to the same owner.

## RLS and trusted operations summary

Student policies are detailed in `security.md`. In summary, direct student operations are limited to owned rows and safe public quiz projections. Workers and backend service-role operations are server-side only and must perform explicit parent ownership checks even when using a role that bypasses RLS.

## Chroma synchronization and recovery

1. Insert canonical chunks with `index_status = 'pending'`.
2. Generate embeddings and upsert `chunk:<chunk_uuid>` into the configured collection.
3. Mark each chunk indexed only after Chroma confirms the upsert.
4. Mark the version ready only after expected-count, dimension, metadata, and sample-retrieval checks pass.
5. On failure, delete or quarantine partial Chroma records for that version and retry the job.
6. Reconciliation compares PostgreSQL expected IDs with Chroma IDs, verifies collection/model/dimension, and repairs missing records.
7. Retrieval filters are derived from the canonical PostgreSQL chunk row; Chroma metadata is not trusted for ownership.

## Worker state-transition diagram

```mermaid
stateDiagram-v2
    [*] --> queued
    queued --> running: atomic claim + lease
    running --> running: heartbeat extends lease
    running --> succeeded: processing and reconciliation pass
    running --> retryable_failed: transient failure
    retryable_failed --> queued: backoff and attempts remain
    running --> dead_letter: permanent failure or max attempts
    running --> queued: lease expires and reaper recovers
    queued --> cancelled: trusted cancellation
    running --> cancelled: cancellation acknowledged
    succeeded --> [*]
    dead_letter --> [*]
    cancelled --> [*]
```

## Worker queue semantics

- Claiming uses a short transaction with `FOR UPDATE SKIP LOCKED`, selecting the earliest eligible `queued` or lease-recovered job.
- The claim atomically sets `status = 'running'`, `worker_id`, `locked_at`, `heartbeat_at`, `lease_expires_at`, and increments `attempt_count`.
- Default lease: 120 seconds; heartbeat interval: 30–40 seconds; all values are configurable.
- A reaper returns `running` jobs with expired leases to `queued` when attempts remain.
- Default maximum attempts: 5.
- Backoff: bounded exponential delay with jitter, for example `min(30s * 2^(attempt-1) + jitter, 30m)`.
- A permanent parser/validation error or exhausted attempts becomes `dead_letter`.
- `idempotency_key` prevents duplicate active or completed work for the same version, job type, source hash, and embedding space.
- A worker crash leaves a lease; the reaper recovers it without requiring manual database edits.
