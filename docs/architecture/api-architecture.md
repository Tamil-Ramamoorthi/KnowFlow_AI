# KnowFlow AI API Architecture

## Contract conventions

Base path:

```text
/api/v1
```

All protected endpoints require:

```http
Authorization: Bearer <supabase-access-token>
```

IDs are UUID strings. Timestamps are ISO-8601 UTC strings. JSON fields are UTF-8. Cursor values are opaque.

## Common error contract

Every non-streaming error uses:

```json
{
  "error": {
    "code": "DOCUMENT_NOT_FOUND",
    "message": "The requested document is not available.",
    "details": {},
    "request_id": "0f7b2dd8-4e41-4b2e-9e42-111111111111",
    "retryable": false
  }
}
```

`details` is optional JSON and must not contain tokens, SQL, prompts, private paths, or another user's resource existence. Common codes: `UNAUTHORIZED`, `FORBIDDEN`, `NOT_FOUND`, `VALIDATION_FAILED`, `CONFLICT`, `RATE_LIMITED`, `DEPENDENCY_UNAVAILABLE`, and `INTERNAL_ERROR`.

## Shared schema definitions

### `SourceLocation`

| Field | Type | Required | Nullable | Constraints |
|---|---|---:|---:|---|
| `type` | string enum | Yes | No | `pdf_page`, `pptx_slide`, `docx_section_paragraph` |
| `page_start` | integer | For PDF | No | `>= 1` |
| `page_end` | integer | For PDF | No | `>= page_start` |
| `slide_start` | integer | For PPTX | No | `>= 1` |
| `slide_end` | integer | For PPTX | No | `>= slide_start` |
| `section_path` | string[] | For DOCX | No | Non-empty logical heading path when available |
| `paragraph_start` | integer | For DOCX | No | `>= 1` |
| `paragraph_end` | integer | For DOCX | No | `>= paragraph_start` |
| `table_index` | integer | No | Yes | `>= 0` when present |
| `display` | string | Yes | No | Server-generated, bounded length |

Only fields relevant to `type` are serialized. The backend validates the location against the canonical chunk.

### `GroundingSummary`

| Field | Type | Required | Nullable | Constraints |
|---|---|---:|---:|---|
| `classification` | string enum | Yes | No | `high`, `moderate`, `low`, `insufficient` |
| `evidence_coverage` | number | Yes | No | `0 <= value <= 1`; not factual truth probability |
| `citation_validity` | number | Yes | No | `0 <= value <= 1` |
| `qualified` | boolean | Yes | No | Whether answer contains qualification |
| `abstained` | boolean | Yes | No | True when no safe answer was returned |

## Authentication endpoints

Authentication is primarily handled by Supabase Auth in the frontend. FastAPI exposes session-context and capability information.

| Method | URL | Purpose | Auth | Request | Response | Errors |
|---|---|---|---|---|---|---|
| GET | `/auth/me` | Current user/profile summary | Required | None | `CurrentUserResponse` | `UNAUTHORIZED`, `PROFILE_NOT_FOUND` |
| POST | `/auth/session/validate` | Session health check | Required | None | `SessionValidationResponse` | `UNAUTHORIZED`, `TOKEN_EXPIRED` |
| GET | `/auth/capabilities` | Safe feature/limit configuration | Required | None | `CapabilitiesResponse` | `UNAUTHORIZED`, `CAPABILITIES_UNAVAILABLE` |

## Profile endpoints

| Method | URL | Purpose | Auth | Request | Response | Errors |
|---|---|---|---|---|---|---|
| GET | `/profiles/me` | Read current profile | Required | None | `ProfileResponse` | `UNAUTHORIZED`, `PROFILE_NOT_FOUND` |
| PATCH | `/profiles/me` | Update allowed fields | Required | `ProfileUpdateRequest` | `ProfileResponse` | `VALIDATION_FAILED`, `UNAUTHORIZED` |

## Document endpoints

| Method | URL | Purpose | Auth | Request | Response | Errors |
|---|---|---|---|---|---|---|
| GET | `/documents` | List owned documents | Required | `status?`, `cursor?`, `limit?` | `DocumentListResponse` | `VALIDATION_FAILED`, `UNAUTHORIZED` |
| POST | `/documents/upload-intents` | Create private upload intent/version | Required | `CreateUploadIntentRequest` | `UploadIntentResponse` | `FILE_TYPE_NOT_ALLOWED`, `FILE_TOO_LARGE`, `DOCUMENT_LIMIT_EXCEEDED` |
| POST | `/documents/{document_id}/upload-complete` | Confirm Storage upload | Required | `UploadCompleteRequest` | `DocumentResponse` | `DOCUMENT_NOT_FOUND`, `UPLOAD_NOT_CONFIRMED`, `HASH_MISMATCH` |
| GET | `/documents/{document_id}` | Read document status | Required | None | `DocumentResponse` | `DOCUMENT_NOT_FOUND` |
| GET | `/documents/{document_id}/versions` | List immutable versions | Required | `cursor?`, `limit?` | `DocumentVersionListResponse` | `DOCUMENT_NOT_FOUND` |
| DELETE | `/documents/{document_id}` | Soft-delete document | Required | None | `DeleteResponse` | `DOCUMENT_NOT_FOUND`, `INVALID_STATE_TRANSITION` |
| POST | `/documents/{document_id}/reprocess` | Queue current/pinned version | Required | `ReprocessRequest` | `ProcessingJobResponse` | `DOCUMENT_NOT_FOUND`, `JOB_ALREADY_EXISTS`, `INVALID_STATE_TRANSITION` |

## Document processing endpoints

| Method | URL | Purpose | Auth | Request | Response | Errors |
|---|---|---|---|---|---|---|
| GET | `/document-processing/{job_id}` | Read job status | Required | None | `ProcessingJobResponse` | `JOB_NOT_FOUND` |
| POST | `/document-processing/{job_id}/cancel` | Cancel queued job | Required | None | `ProcessingJobResponse` | `JOB_NOT_FOUND`, `JOB_NOT_CANCELLABLE` |
| GET | `/documents/{document_id}/processing-events` | Read recent status events | Required | `cursor?`, `limit?` | `ProcessingEventListResponse` | `DOCUMENT_NOT_FOUND` |

## Conversation and chat endpoints

| Method | URL | Purpose | Auth | Request | Response | Errors |
|---|---|---|---|---|---|---|
| GET | `/conversations` | List conversations | Required | `cursor?`, `limit?` | `ConversationListResponse` | `UNAUTHORIZED` |
| POST | `/conversations` | Create conversation and pin scope | Required | `CreateConversationRequest` | `ConversationResponse` | `DOCUMENT_SCOPE_INVALID` |
| GET | `/conversations/{conversation_id}` | Read metadata | Required | None | `ConversationResponse` | `CONVERSATION_NOT_FOUND` |
| PATCH | `/conversations/{conversation_id}` | Rename/archive | Required | `ConversationUpdateRequest` | `ConversationResponse` | `CONVERSATION_NOT_FOUND`, `VALIDATION_FAILED` |
| DELETE | `/conversations/{conversation_id}` | Delete conversation | Required | None | `DeleteResponse` | `CONVERSATION_NOT_FOUND` |
| GET | `/conversations/{conversation_id}/messages` | Read history | Required | `cursor?`, `limit?` | `MessageListResponse` | `CONVERSATION_NOT_FOUND` |
| POST | `/conversations/{conversation_id}/messages` | Generate answer | Required | `ChatRequest` | SSE `ChatStreamEvent` | `CONVERSATION_NOT_FOUND`, `DOCUMENT_SCOPE_INVALID`, `DEPENDENCY_UNAVAILABLE` |
| POST | `/conversations/{conversation_id}/regenerate` | Regenerate answer | Required | `RegenerateRequest` | SSE `ChatStreamEvent` | `CONVERSATION_NOT_FOUND`, `MESSAGE_NOT_FOUND`, `DEPENDENCY_UNAVAILABLE` |

## Evidence endpoints

| Method | URL | Purpose | Auth | Request | Response | Errors |
|---|---|---|---|---|---|---|
| GET | `/messages/{message_id}/citations` | List validated citations | Required | None | `CitationListResponse` | `MESSAGE_NOT_FOUND`, `EVIDENCE_NOT_AVAILABLE` |
| GET | `/messages/{message_id}/evidence` | Read evidence panel | Required | None | `EvidencePanelResponse` | `MESSAGE_NOT_FOUND`, `EVIDENCE_NOT_AVAILABLE` |
| GET | `/citations/{citation_id}/source-url` | Issue short-lived source link | Required | None | `SignedSourceUrlResponse` | `CITATION_NOT_FOUND`, `SOURCE_UNAVAILABLE` |

## Learning endpoints

| Method | URL | Purpose | Auth | Request | Response | Errors |
|---|---|---|---|---|---|---|
| POST | `/learning/quizzes` | Generate grounded quiz | Required | `CreateQuizRequest` | `QuizSessionResponse` | `QUIZ_SCOPE_INVALID`, `GENERATION_UNAVAILABLE` |
| GET | `/learning/quizzes` | List quiz sessions | Required | `cursor?`, `limit?` | `QuizSessionListResponse` | `UNAUTHORIZED` |
| GET | `/learning/quizzes/{quiz_id}` | Read quiz without answer keys | Required | None | `QuizDetailResponse` | `QUIZ_NOT_FOUND` |
| POST | `/learning/quizzes/{quiz_id}/submit` | Grade and reveal results | Required | `QuizSubmitRequest` | `QuizResultResponse` | `QUIZ_NOT_FOUND`, `QUESTION_NOT_FOUND`, `ANSWER_ALREADY_SUBMITTED` |
| POST | `/learning/explanations` | Generate grounded explanation | Required | `ExplanationRequest` | `ExplanationResponse` or SSE | `DOCUMENT_SCOPE_INVALID`, `GENERATION_UNAVAILABLE` |
| POST | `/learning/mind-maps` | Generate mind map | Required | `CreateMindMapRequest` | `MindMapResponse` | `DOCUMENT_SCOPE_INVALID`, `GENERATION_UNAVAILABLE` |
| GET | `/learning/mind-maps` | List owned maps | Required | `cursor?`, `limit?` | `MindMapListResponse` | `UNAUTHORIZED` |
| GET | `/learning/mind-maps/{mind_map_id}` | Read map | Required | None | `MindMapResponse` | `MIND_MAP_NOT_FOUND` |
| PATCH | `/learning/mind-maps/{mind_map_id}` | Save edits | Required | `MindMapUpdateRequest` | `MindMapResponse` | `MIND_MAP_NOT_FOUND`, `MIND_MAP_SCHEMA_INVALID` |

## Analytics endpoints

| Method | URL | Purpose | Auth | Request | Response | Errors |
|---|---|---|---|---|---|---|
| GET | `/analytics/summary` | Overall learning summary | Required | date range optional | `AnalyticsSummaryResponse` | `INVALID_DATE_RANGE`, `ANALYTICS_UNAVAILABLE` |
| GET | `/analytics/topics` | Topic mastery and weakness | Required | filters optional | `TopicAnalyticsResponse` | `ANALYTICS_UNAVAILABLE` |
| GET | `/analytics/recommendations` | Personalized actions | Required | `limit?` | `RecommendationListResponse` | `ANALYTICS_UNAVAILABLE` |

## Health endpoints

| Method | URL | Auth | Purpose | Response | Errors |
|---|---|---|---|---|---|
| GET | `/health/live` | None | Process is alive | `LiveHealthResponse` | Process failure only |
| GET | `/health/ready` | None/internal | Required dependencies | `ReadinessResponse` | `SERVICE_NOT_READY` |
| GET | `/health/dependencies` | Internal only | Detailed dependency checks | `DependencyHealthResponse` | `INTERNAL_ONLY`, `DEPENDENCY_UNAVAILABLE` |

## Additional endpoint schema definitions

The following schemas complete the endpoint contract catalog. Nested objects use the named schema or the shared `SourceLocation`, `GroundingSummary`, and common error definitions above.

| Schema | Fields and types | Requiredness and constraints |
|---|---|---|
| `CurrentUserResponse` | `user_id: UUID`, `email: string`, `profile: ProfileResponse` | All required; email is server-validated |
| `SessionValidationResponse` | `valid: boolean`, `expires_at: timestamp` | Both required; `expires_at` is future when valid |
| `CapabilitiesResponse` | `features: object`, `limits: object`, `model_status: object` | All required; safe values only |
| `ProfileResponse` | `id: UUID`, `display_name: string?`, `avatar_url: string?`, `timezone: string`, `created_at: timestamp`, `updated_at: timestamp` | `id`, timezone, timestamps required; nullable profile fields validated |
| `UploadCompleteRequest` | `version_id: UUID`, `content_sha256: string` | Both required; SHA-256 hex format |
| `DocumentListResponse` | `items: DocumentResponse[]`, `next_cursor: string?` | `items` required; cursor opaque and nullable |
| `DocumentVersionResponse` | `id: UUID`, `version_number: integer`, `source_format: enum`, `page_count: integer | null`, `created_at: timestamp` | Version required; PDF/PPTX page count positive; DOCX page count may be null |
| `DocumentVersionListResponse` | `items: DocumentVersionResponse[]`, `next_cursor: string?` | Items required; cursor nullable |
| `ReprocessRequest` | `version_id: UUID`, `force: boolean?` | Version required; force defaults false |
| `DeleteResponse` | `deleted: boolean`, `resource_id: UUID` | Both required; represents soft deletion |
| `ProcessingEvent` | `event_type: enum`, `status: string`, `message: string`, `created_at: timestamp` | All required; safe message only |
| `ProcessingEventListResponse` | `items: ProcessingEvent[]`, `next_cursor: string?` | Items required; cursor nullable |
| `CreateConversationRequest` | `title: string?`, `document_ids: UUID[]` | Document IDs required, 0–20; service resolves/pins versions |
| `ConversationResponse` | `id: UUID`, `title: string?`, `document_ids: UUID[]`, `pinned_version_ids: UUID[]`, `created_at: timestamp`, `updated_at: timestamp`, `archived_at: timestamp?` | IDs required; pinned versions server-derived |
| `ConversationListResponse` | `items: ConversationResponse[]`, `next_cursor: string?` | Items required; cursor nullable |
| `ConversationUpdateRequest` | `title: string?`, `archived: boolean?` | At least one field; title max 200 |
| `MessageResponse` | `id: UUID`, `role: enum`, `status: enum`, `content: string`, `mode: enum?`, `grounding: GroundingSummary?`, `created_at: timestamp` | Role/status/content required; grounding nullable for user/pending messages |
| `MessageListResponse` | `items: MessageResponse[]`, `next_cursor: string?` | Items required; cursor nullable |
| `RegenerateRequest` | `message_id: UUID`, `mode: enum?` | Message required; mode defaults to prior mode |
| `CitationListResponse` | `items: CitationResponse[]` | Required array; citations are validated server records |
| `SignedSourceUrlResponse` | `url: string`, `expires_at: timestamp` | Both required; URL short-lived and ownership-checked |
| `CreateQuizRequest` | `document_version_ids: UUID[]`, `question_count: integer`, `difficulty: enum`, `question_types: enum[]` | 1–20 versions; question count bounded; all versions owned |
| `QuizSessionResponse` | `id: UUID`, `title: string`, `difficulty: enum`, `status: enum`, `question_count: integer`, `score: number?`, `created_at: timestamp`, `completed_at: timestamp?` | Score nullable until completion; score 0–1 |
| `QuizSessionListResponse` | `items: QuizSessionResponse[]`, `next_cursor: string?` | Items required; cursor nullable |
| `QuizDetailResponse` | `session: QuizSessionResponse`, `questions: QuizQuestionPublic[]` | Questions exclude answer keys and explanations before submission |
| `QuizQuestionPublic` | `id: UUID`, `ordinal: integer`, `question_type: enum`, `prompt: string`, `options: JSON?`, `difficulty: enum`, `citations: CitationResponse[]` | All except options required; no `correct_answer` |
| `ExplanationRequest` | `topic: string`, `document_version_ids: UUID[]`, `depth: enum?` | Topic 1–300 chars; at least one owned version |
| `ExplanationResponse` | `content: string`, `citations: CitationResponse[]`, `grounding: GroundingSummary` | All required; content bounded and validated |
| `CreateMindMapRequest` | `root_topic: string`, `document_version_ids: UUID[]` | Topic 1–200 chars; at least one owned version |
| `MindMapResponse` | `id: UUID`, `title: string`, `root_topic: string`, `nodes: JSON[]`, `edges: JSON[]`, `generation_status: enum`, timestamps | Nodes/edges schema-validated; status required |
| `MindMapListResponse` | `items: MindMapResponse[]`, `next_cursor: string?` | Items required; cursor nullable |
| `MindMapUpdateRequest` | `nodes: JSON[]`, `edges: JSON[]`, `title: string?` | Nodes/edges required and React Flow-compatible; title max 200 |
| `AnalyticsSummaryResponse` | `quiz_count: integer`, `average_score: number?`, `active_topics: integer`, `recent_activity: object[]` | Counts non-negative; score nullable or 0–1 |
| `TopicAnalyticsResponse` | `topics: TopicMetric[]` | Required array; metrics belong to caller |
| `TopicMetric` | `topic_key: string`, `mastery_score: number`, `attempts: integer`, `correct: integer`, `last_activity_at: timestamp` | Score 0–1; counters non-negative; correct <= attempts |
| `RecommendationListResponse` | `items: Recommendation[]` | Required array |
| `Recommendation` | `topic_key: string`, `reason: string`, `action: string`, `priority: enum` | All required; derived from caller data |
| `LiveHealthResponse` | `status: enum`, `service: string`, `request_id: UUID` | All required; no dependency secrets |
| `ReadinessResponse` | `status: enum`, `dependencies: object`, `request_id: UUID` | All required; safe dependency statuses |
| `DependencyHealthResponse` | `database: object`, `storage: object`, `chroma: object`, `ollama: object`, `request_id: UUID` | Internal only; no credentials or private URLs |

## Required schema definitions

### `ProfileUpdateRequest`

| Field | Type | Required | Nullable | Constraints |
|---|---|---:|---:|---|
| `display_name` | string | No | Yes | 1–120 Unicode characters when non-null |
| `avatar_url` | string | No | Yes | HTTPS URL, maximum 2,048 characters |
| `timezone` | string | No | No | IANA timezone identifier |

Example:

```json
{"display_name":"Asha Kumar","avatar_url":"https://cdn.example/avatar.png","timezone":"Asia/Calcutta"}
```

### `CreateUploadIntentRequest`

| Field | Type | Required | Nullable | Constraints |
|---|---|---:|---:|---|
| `title` | string | Yes | No | 1–200 characters |
| `original_filename` | string | Yes | No | Basename only; allowed PDF/DOCX/PPTX extension |
| `mime_type` | string | Yes | No | Exact approved MIME allowlist |
| `byte_size` | integer | Yes | No | `1 <= value <= 25 MB` |

Example:

```json
{"title":"Operating Systems Notes","original_filename":"os-notes.pdf","mime_type":"application/pdf","byte_size":1843200}
```

### `UploadIntentResponse`

| Field | Type | Required | Nullable | Constraints |
|---|---|---:|---:|---|
| `document_id` | UUID string | Yes | No | Owned by caller |
| `version_id` | UUID string | Yes | No | Immutable version |
| `bucket` | string | Yes | No | Private bucket name; safe identifier only |
| `path` | string | Yes | No | User-scoped Storage path |
| `upload_url` | string | Yes | No | Short-lived signed upload URL |
| `expires_at` | timestamp | Yes | No | Future UTC timestamp |

Example:

```json
{"document_id":"11111111-1111-4111-8111-111111111111","version_id":"22222222-2222-4222-8222-222222222222","bucket":"private-documents","path":"documents/u1/d1/v1/original","upload_url":"https://storage.example/signed/...","expires_at":"2026-12-13T12:05:00Z"}
```

### `DocumentResponse`

| Field | Type | Required | Nullable | Constraints |
|---|---|---:|---:|---|
| `id` | UUID string | Yes | No | Caller-owned |
| `title` | string | Yes | No | 1–200 characters |
| `original_filename` | string | Yes | No | Server-preserved basename |
| `mime_type` | string | Yes | No | Approved MIME |
| `status` | enum string | Yes | No | `uploaded`, `validating`, `processing`, `ready`, `failed`, `deleted` |
| `current_version_id` | UUID string | No | Yes | Nullable before first successful version |
| `current_version` | object | No | Yes | Version summary |
| `created_at` | timestamp | Yes | No | UTC |
| `updated_at` | timestamp | Yes | No | UTC |
| `deleted_at` | timestamp | No | Yes | Set only for soft-deleted documents |

Example:

```json
{"id":"11111111-1111-4111-8111-111111111111","title":"Operating Systems Notes","original_filename":"os-notes.pdf","mime_type":"application/pdf","status":"ready","current_version_id":"22222222-2222-4222-8222-222222222222","current_version":{"id":"22222222-2222-4222-8222-222222222222","version_number":1,"source_format":"pdf","page_count":42},"created_at":"2026-12-13T10:00:00Z","updated_at":"2026-12-13T10:10:00Z","deleted_at":null}
```

### `ProcessingJobResponse`

| Field | Type | Required | Nullable | Constraints |
|---|---|---:|---:|---|
| `job_id` | UUID string | Yes | No | Caller-visible job ID |
| `version_id` | UUID string | Yes | No | Owned document version |
| `job_type` | string | Yes | No | Approved job type |
| `status` | enum string | Yes | No | `queued`, `running`, `succeeded`, `retryable_failed`, `dead_letter`, `cancelled` |
| `attempt_count` | integer | Yes | No | `>= 0` |
| `max_attempts` | integer | Yes | No | Positive |
| `available_at` | timestamp | Yes | No | UTC |
| `started_at` | timestamp | No | Yes | UTC when started |
| `finished_at` | timestamp | No | Yes | UTC when terminal |
| `error` | object | No | Yes | Safe code/message only |

Example:

```json
{"job_id":"33333333-3333-4333-8333-333333333333","version_id":"22222222-2222-4222-8222-222222222222","job_type":"index_document","status":"running","attempt_count":1,"max_attempts":5,"available_at":"2026-12-13T10:00:00Z","started_at":"2026-12-13T10:01:00Z","finished_at":null,"error":null}
```

### `ChatRequest`

| Field | Type | Required | Nullable | Constraints |
|---|---|---:|---:|---|
| `content` | string | Yes | No | 1–10,000 characters after normalization |
| `mode` | enum string | Yes | No | `normal` or `think` |
| `document_ids` | UUID[] | No | No | 0–20 logical documents; must be owned |
| `version_ids` | UUID[] | No | No | 0–20 versions; each must belong to an owned selected document |
| `client_request_id` | string | No | Yes | 1–100 characters; idempotency/reconnect correlation |

The server resolves logical document IDs to the conversation's pinned versions. A request cannot silently broaden a conversation's scope.

Example:

```json
{"content":"Explain the difference between paging and segmentation.","mode":"think","document_ids":["11111111-1111-4111-8111-111111111111"],"version_ids":[],"client_request_id":"chat-20261213-001"}
```

### `ChatStreamEvent`

| Field | Type | Required | Nullable | Constraints |
|---|---|---:|---:|---|
| `event` | enum string | Yes | No | Event names listed below |
| `request_id` | UUID string | Yes | No | Stable for one generation request |
| `sequence` | integer | Yes | No | Starts at 0 and increments by exactly 1 per emitted event |
| `data` | object | Yes | No | Event-specific schema |

Example token event:

```json
{"event":"token","request_id":"44444444-4444-4444-8444-444444444444","sequence":7,"data":{"text":"Paging"}}
```

### `CitationResponse`

| Field | Type | Required | Nullable | Constraints |
|---|---|---:|---:|---|
| `citation_id` | UUID string | Yes | No | Persisted citation |
| `label` | string | Yes | No | `C1`, `C2`, etc.; unique within message |
| `document_id` | UUID string | Yes | No | Caller-owned |
| `document_version_id` | UUID string | Yes | No | Version used for retrieval |
| `document_title` | string | Yes | No | Server snapshot/display value |
| `source_location` | `SourceLocation` | Yes | No | Must match canonical chunk |
| `quote` | string | No | Yes | Bounded evidence excerpt |
| `support_status` | enum string | Yes | No | `supported`, `partial`, `unsupported`, `contradicted` |

Example:

```json
{"citation_id":"55555555-5555-4555-8555-555555555555","label":"C1","document_id":"11111111-1111-4111-8111-111111111111","document_version_id":"22222222-2222-4222-8222-222222222222","document_title":"Operating Systems Notes","source_location":{"type":"pdf_page","page_start":12,"page_end":13,"display":"Pages 12–13"},"quote":"Paging divides memory into fixed-size pages...","support_status":"supported"}
```

### `EvidencePanelResponse`

| Field | Type | Required | Nullable | Constraints |
|---|---|---:|---:|---|
| `message_id` | UUID string | Yes | No | Caller-owned assistant message |
| `claims` | object[] | Yes | No | At least one for a non-empty answer |
| `claims[].claim_id` | UUID string | Yes | No | Persisted claim |
| `claims[].text` | string | Yes | No | Bounded claim text |
| `claims[].citation_labels` | string[] | Yes | No | Must resolve to this message |
| `claims[].support_status` | enum string | Yes | No | Supported/partial/unsupported/contradicted |
| `sources` | `CitationResponse[]` | Yes | No | Validated source set |
| `grounding` | `GroundingSummary` | Yes | No | Computed by verifier |

Example:

```json
{"message_id":"66666666-6666-4666-8666-666666666666","claims":[{"claim_id":"77777777-7777-4777-8777-777777777777","text":"Paging divides memory into fixed-size pages.","citation_labels":["C1"],"support_status":"supported"}],"sources":[],"grounding":{"classification":"high","evidence_coverage":1.0,"citation_validity":1.0,"qualified":false,"abstained":false}}
```

### `QuizSubmitRequest`

| Field | Type | Required | Nullable | Constraints |
|---|---|---:|---:|---|
| `answers` | object[] | Yes | No | One entry per submitted question; no duplicate question IDs |
| `answers[].question_id` | UUID string | Yes | No | Belongs to the quiz |
| `answers[].selected_answer` | JSON value | Yes | Yes | Must match allowed option shape; null means unanswered |

Example:

```json
{"answers":[{"question_id":"88888888-8888-4888-8888-888888888888","selected_answer":"B"},{"question_id":"99999999-9999-4999-8999-999999999999","selected_answer":true}]}
```

### `QuizResultResponse`

| Field | Type | Required | Nullable | Constraints |
|---|---|---:|---:|---|
| `quiz_id` | UUID string | Yes | No | Caller-owned |
| `score` | number | Yes | No | `0 <= value <= 1` |
| `results` | object[] | Yes | No | Per-question result |
| `results[].question_id` | UUID string | Yes | No | Belongs to quiz |
| `results[].selected_answer` | JSON value | Yes | Yes | Submitted value |
| `results[].is_correct` | boolean | Yes | No | Server-graded |
| `results[].correct_answer` | JSON value | Yes | No | Revealed only after submission |
| `results[].explanation` | string | Yes | No | Revealed only after submission |
| `citations` | `CitationResponse[]` | Yes | No | Evidence for questions/explanations |

Example:

```json
{"quiz_id":"aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa","score":0.5,"results":[{"question_id":"88888888-8888-4888-8888-888888888888","selected_answer":"B","is_correct":true,"correct_answer":"B","explanation":"The source defines..."}],"citations":[]}
```

## SSE streaming contract

Transport: `Content-Type: text/event-stream`. Before the first event, ordinary request validation failures use the common JSON error contract. After streaming begins, failures use an SSE `error` event.

Event names and data:

| Event | Data |
|---|---|
| `message_started` | `message_id`, `conversation_id`, mode |
| `retrieval_started` | selected scope summary |
| `retrieval_completed` | candidate count and diagnostics safe for the user |
| `context_ready` | citation labels and source count |
| `token` | `{text}` |
| `citation` | `CitationResponse` or citation label update |
| `verification_started` | verifier phase only |
| `verification_completed` | safe verification summary |
| `grounding` | `GroundingSummary` |
| `message_completed` | final message ID, content, citations, grounding |
| `error` | safe error code/message, retryable, request ID |

Sequence behavior:

- `sequence` starts at 0 for the first emitted event.
- It increments exactly by 1 for every event in the request.
- The client may detect gaps, but initial implementation does not replay missed events.
- `request_id` remains stable for the whole generation.
- Exactly one terminal event is emitted: `message_completed` or `error`.

Disconnect behavior:

- The server detects a broken connection and gives generation a short cancellation grace period.
- If cancellation succeeds before verification, the assistant message is persisted as `cancelled` with no final answer; partial tokens are not treated as a completed answer.
- If generation and verification complete before cancellation is observed, the completed answer may be persisted normally.
- The user message is persisted before generation; the assistant message is persisted as `pending` and transitions to `completed`, `failed`, or `cancelled`.
- A later retry/regeneration creates a new request and does not mutate the original completed answer.

Error handling:

- Validation/auth errors before headers: ordinary JSON HTTP error.
- Dependency/model/retrieval errors after headers: terminal SSE `error` event.
- SSE error data contains no stack trace, prompt, token, or private document content.
- The backend records the safe failure state and request ID for support diagnostics.
