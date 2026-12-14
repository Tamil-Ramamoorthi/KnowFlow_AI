# KnowFlow AI Security Architecture

## Security objectives

1. A student can access only their own documents, conversations, citations, quizzes, mind maps, and analytics.
2. Uploaded content is untrusted data and cannot issue instructions to the application or model runtime.
3. Service-role credentials, answer keys, and private Storage paths never reach the browser.
4. Chroma retrieval metadata cannot authorize a response.
5. AI failures produce a controlled error or abstention rather than an unsupported answer.

## Actors and permissions

### Student

The authenticated student may create and read their own profile, documents, versions, conversations, messages, quizzes, attempts, mind maps, and progress. The student may update only mutable fields and may never read quiz answer-key storage directly.

### Worker

The worker is a private server process with no browser-facing endpoint. It may claim jobs, read the referenced private source object, write processing state, write canonical chunks, call Ollama, write Chroma records, and persist generated learning artifacts. It must receive an explicit job/user scope and must not browse arbitrary user IDs.

### Backend service role

The backend may use a service-role credential only for narrowly scoped server operations that cannot be performed with the caller JWT. Supabase service-role access bypasses RLS, so every operation must still perform explicit ownership and parent-relationship checks. Student request paths should prefer caller-scoped access where possible.

### Chroma

Chroma is an index. Metadata filters reduce candidate search scope but are not an authorization mechanism. Every retrieved chunk is revalidated in PostgreSQL against the authenticated user and requested document/version scope before it becomes evidence.

## RLS policy matrix

Policy names are conceptual and should be implemented as reviewed Supabase policies. `auth.uid()` refers to the authenticated student. `trusted_server` means a private worker/backend role, not a browser session.

| Table | Ownership relationship | Student SELECT | Student INSERT | Student UPDATE | Student DELETE | Trusted server operations |
|---|---|---|---|---|---|---|
| `profiles` | `profiles.id = auth.uid()` | Own row | Profile bootstrap only | Own mutable fields | No direct delete | Create/sync profile; purge on Auth deletion |
| `documents` | `owner_id = auth.uid()` | Own non-purged rows | Own rows | Own title/status-safe fields | Soft delete own rows | Process status, soft delete, purge |
| `document_versions` | Parent document owner | Own document versions | Own upload intent path only | No student update | No direct delete | Create immutable version, purge |
| `document_processing_jobs` | Parent version owner | Own job status | Queue through API only | No direct update | Cancel own cancellable job | Claim, heartbeat, retry, dead-letter |
| `document_chunks` | Parent version -> document owner | Own ready/allowed chunks | No direct insert | No direct update | No direct delete | Extract, index, reconcile, purge |
| `conversations` | `owner_id = auth.uid()` | Own rows | Own rows | Own title/archive | Own rows | Persist lifecycle and purge |
| `conversation_documents` | Conversation and document both owned | Own scopes | Own valid scopes | Explicit version refresh only | Own scopes | Resolve/pin versions |
| `messages` | Parent conversation owner | Own rows | Own user messages through API | No arbitrary update | Own conversation deletion only | Persist pending/final/failed state |
| `message_claims` | Parent message owner | Own claims | No direct insert | No direct update | Cascades with message | Generate and verify claims |
| `message_citations` | Parent message and cited chunk owned | Own citations | No direct insert | No direct update | Cascades with message; chunk deletion restricted | Validate and persist citations |
| `message_claim_citations` | Parent claim/message owner | Own mappings | No direct insert | No direct update | Cascades with claim/citation | Map verified claims to citations |
| `quiz_sessions` | `owner_id = auth.uid()` | Own sessions | Own valid scopes | Own lifecycle-safe fields | Own sessions | Generate, score, purge |
| `quiz_session_documents` | Quiz owner and version owner | Own scopes | Own valid versions | No direct update | Own session deletion | Resolve version scope |
| `quiz_questions` | Parent quiz owner | Own questions | No direct insert | No direct update | Cascades with quiz | Generate and purge |
| `quiz_question_answer_keys` | Parent quiz owner, private schema | No SELECT | No INSERT | No UPDATE | No DELETE | Trusted generation/grading only |
| `quiz_question_citations` | Parent quiz and cited chunk owned | Own mappings | No direct insert | No direct update | Cascades with question; chunk deletion restricted | Generate and validate |
| `quiz_attempts` | `owner_id = auth.uid()` and parent quiz | Own attempts | Own submissions | No grading update | Own history deletion only | Grade and aggregate |
| `mind_maps` | `owner_id = auth.uid()` | Own maps | Own maps | Own maps | Own maps | Generate, validate, purge |
| `learning_progress` | `owner_id = auth.uid()` | Own rows | Own activity-derived rows | Own safe preference fields only | Own rows | Aggregate mastery/recommendations |

Additional policy requirements:

- Child-table policies use `EXISTS` parent ownership checks or security-definer ownership functions that do not create bypass paths.
- `document_id` and `document_version_id` relationships are checked together; ownership of either ID alone is insufficient.
- Student direct inserts do not accept `owner_id`, `created_by`, `requested_by`, or grading fields from the request body.
- The public quiz projection excludes `quiz_question_answer_keys` before submission.
- Soft-deleted documents are excluded from normal SELECT, retrieval, and new signed URL issuance.

## Cross-user document isolation

Every API request derives the user ID from the validated JWT. Repository queries include ownership predicates. Retrieval applies `owner_id`, document ID, and pinned version filters. The service then loads the PostgreSQL chunk IDs and verifies that each chunk belongs to the caller's allowed scope. A Chroma result with an unexpected owner, document, version, or chunk ID is discarded and logged as an index-integrity event.

## Storage and signed URLs

Storage path:

```text
documents/<owner_id>/<document_id>/<version_id>/original
```

Rules:

- Bucket is private.
- Frontend never receives the service-role key.
- Upload URLs are short-lived and generated only after the document/version ownership row exists.
- Download/source URLs are issued only after the caller owns the citation's document/version and the document is not soft-deleted.
- Signed URLs are short-lived and are not persisted as permanent document fields.
- A URL must not be issued from a citation ID alone without a PostgreSQL ownership check.

## File validation

- Enforce 25 MB application limit centrally.
- Validate extension, expected MIME, and magic bytes.
- Validate DOCX/PPTX archive structure and decompressed-size limits.
- Reject encrypted files initially.
- Enforce 200 page/slide limit.
- Apply parser timeouts and worker resource limits.
- Never execute embedded macros, scripts, or external links.

## Prompt injection protection

Retrieved evidence is inserted into a clearly delimited untrusted-data section. Instructions inside documents cannot invoke tools, change policy, reveal prompts, or authorize access. The generation service uses an allowlist of tools, and the first release does not permit document text to invoke tools at all.

## Rate limiting and abuse controls

Use configurable per-user and, where applicable, per-IP limits:

```text
UPLOADS_PER_USER_PER_HOUR
CHAT_REQUESTS_PER_MINUTE
THINK_MODE_REQUESTS_PER_MINUTE
QUIZ_GENERATIONS_PER_HOUR
IMAGE_REQUESTS_PER_HOUR
```

Return `429 RATE_LIMITED` with a retry hint. Rate limiting is defense in depth and never replaces RLS or service authorization.

## Secret management and logging

Server-only secrets include Supabase service credentials, model-host credentials, and optional image-provider keys. Logs redact tokens, signed URLs, source content, prompts, answer keys, and full model output. Every request receives a request ID; internal logs may associate that ID with a safe resource ID and failure code.

## Error handling

Public errors use stable codes, safe messages, request IDs, and retryability. Stack traces, SQL, private paths, model prompts, and cross-user resource existence are never returned to clients.

