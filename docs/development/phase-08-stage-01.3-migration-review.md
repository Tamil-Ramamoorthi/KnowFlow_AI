# Phase 08 Stage 01.3: Migration Review and Validation

## Overall review status

**NEEDS FIXES**

The three migrations are ordered correctly for a clean Supabase database and
the Phase 08 foreign keys are compatible with the canonical document schema.
However, the migrations should not yet be approved because document RLS
permits students to update processing-sensitive fields, and the Phase 08
citation trigger does not require the cited chunk to be indexed under a ready,
non-deleted document. SQL execution was not completed because neither a local
PostgreSQL client nor a running local PostgreSQL/Docker database was available.

No migration was applied to Supabase and no remote data was changed.

## Scope reviewed

The following files were inspected completely:

1. `supabase/migrations/202612130001_phase02_profiles.sql`
2. `supabase/migrations/2026121300015_canonical_document_schema.sql`
3. `supabase/migrations/202612130002_phase08_conversations.sql`

The review also compared the migrations with:

- `backend/app/repositories/documents.py`
- `backend/app/schemas/documents.py`
- `backend/app/embeddings/indexing.py`
- `backend/app/integrations/chroma/repository.py`
- `docs/architecture/database-design.md`
- `docs/architecture/security.md`
- `docs/development/phase-03-document-processing.md`

## Migration dependency review

### Result: PASSED for clean Supabase ordering

The intended order is valid:

1. Profiles and Auth user trigger.
2. Canonical document tables and document-version foreign keys.
3. Conversation, message, claim and citation tables.

The canonical migration checks that `public.profiles` exists before creating
document tables. The Phase 08 migration checks that `profiles`, `documents`,
`document_versions` and `document_chunks` exist before creating conversation
tables.

The composite unique constraint on `document_versions(document_id, id)`
correctly supports the Phase 08 foreign key:

```sql
foreign key (document_id, document_version_id)
references public.document_versions(document_id, id)
```

### Migration-order caveat

The intermediate migration version `2026121300015` sorts between the existing
Phase 02 and Phase 08 versions in the current directory. This should be
verified with the chosen Supabase CLI version before remote application. No
migration was applied during this review.

## SQL correctness findings

### Canonical document migration

The following were structurally correct:

- UUID primary keys and profile/document/version foreign keys.
- Deferred `documents.current_version_id` foreign key.
- Same-document current-version trigger.
- Version-number, content-hash and composite-key uniqueness.
- Stable `chunk:<uuid>` Chroma ID constraint.
- Chunk index and Chroma identity uniqueness.
- Processing-job idempotency and active-job partial uniqueness.
- Timestamp types using `timestamptz`.
- Search-vector trigger and GIN index.
- Immutable version update protection.
- Trusted purge can still cascade-delete versions because the immutability
  trigger blocks updates, not deletes.

### Phase 02 profile migration

The profile migration is compatible with the document foreign keys and uses a
safe `SECURITY DEFINER` profile-creation trigger with a restricted
`search_path`.

### Phase 08 migration

The following relationships are valid:

- Conversations to profiles.
- Conversation scope to documents.
- Conversation scope to pinned document versions.
- Messages to conversations and profiles.
- Claims to messages.
- Citations to documents, versions and chunks.
- Claim-citation mappings to claims and citations.

The citation and claim-citation triggers preserve canonical source metadata and
same-message relationships.

## Critical issues requiring correction

### 1. Student document UPDATE policy is too broad — HIGH

`documents_update_own` permits an owner to update any mutable column, subject
only to the table checks. A student can therefore attempt to change:

- `status` to `ready` without completed extraction/indexing.
- `current_version_id` before processing is complete.
- `deleted_at` and `status` to restore or soft-delete a document directly.

The current-version trigger checks only that the version belongs to the same
document; it does not prove that the version is processed or indexed.

Recommended correction:

- Restrict authenticated student updates to presentation fields such as
  `title`, or expose a narrowly scoped database function/API operation.
- Reserve status, current-version and deletion transitions for trusted backend
  operations.
- If direct updates remain supported, add transition triggers that reject
  student changes to processing-controlled fields and require a ready version
  before `status = 'ready'`.

### 2. Citation trigger does not require ready/indexed evidence — HIGH

`validate_message_citation_source()` validates the chunk, document, version,
source location and embedding metadata, but does not check:

- `documents.status = 'ready'`.
- `documents.deleted_at is null`.
- `document_chunks.index_status = 'indexed'`.

The Phase 08 citation tables are written by trusted server operations, so RLS
alone does not prevent a stale or non-indexed citation from being persisted.

Recommended correction:

- Add these predicates to the citation validation trigger, or guarantee them
  in a single trusted citation-persistence function with an equivalent
  transaction-level check.
- Keep the Phase 05 PostgreSQL canonical validation as the primary application
  check; the database constraint is defense in depth.

## Security and RLS findings

### Passed

- RLS is enabled on profiles, all canonical document tables and all Phase 08
  tables.
- Document child reads inherit ownership through document versions.
- Chunk reads require an owned, ready, non-deleted document and indexed state.
- Processing-job reads inherit ownership through the parent document.
- Phase 08 messages, claims, citations and mappings inherit conversation
  ownership through parent relationships.
- Message triggers overwrite the denormalized `owner_id` from the
  conversation owner.
- Citation triggers overwrite source metadata from canonical PostgreSQL rows.
- ChromaDB is not used as an authorization source.
- No service-role credentials are exposed by these migrations.

### Hardening recommendations

1. Revoke table privileges from `PUBLIC` explicitly in the Phase 02 migration,
   not only from `anon`, then grant only the intended roles.
2. Change Phase 08 `SECURITY DEFINER` functions from
   `set search_path = pg_catalog, public` to an empty or fully controlled
   search path, with every application object schema-qualified. The current
   functions do qualify their table references, but excluding `public` is the
   safer Supabase pattern.
3. Document the required trusted purge order because document/version/chunk
   deletion is restricted by persisted message citations.

## Current-version consistency

### Result: PARTIALLY PASSED

The direct deferred foreign key and deferred trigger correctly enforce:

- The referenced version exists.
- The referenced version belongs to the same logical document.

They do not enforce that the selected version is ready, indexed or the latest
version. That is acceptable only if current-version transitions remain a
trusted backend operation. The current broad student update policy makes this
an approval blocker.

## Chunks, hashes and Chroma metadata

### Result: PASSED with application-level limitations

The schema correctly defines:

- Canonical UUID chunk IDs.
- SHA-256 string format checks.
- Format-neutral `source_location` JSONB.
- `embedding_model` and `embedding_dimension`.
- `chroma_collection` and stable `chroma_id`.
- `index_status` values.
- Unique `(document_version_id, chunk_index)`.
- Unique `(chroma_collection, chroma_id)`.

The backend repository reads the expected columns:

`id`, `document_version_id`, `chunk_index`, `content`,
`content_sha256`, `source_location`, `embedding_model`,
`embedding_dimension`, and `index_status`.

The Chroma repository uses the expected `chunk:<uuid>` IDs and 768-dimensional
embedding validation.

Limitations:

- The database checks hash format but not that the hash equals the stored
  content. The application/reconciliation process remains responsible for
  recomputing hashes.
- The database checks source-location type and display fields, but not all
  page, slide, paragraph and range requirements enforced by the Pydantic
  `SourceLocation` model. A database trigger or stricter JSON validation would
  improve defense in depth.
- The database does not hard-code the approved model and dimension. This is
  appropriate for future model changes, provided the application and Chroma
  collection metadata checks remain mandatory.

## Backend compatibility findings

### Result: PARTIALLY PASSED

The repository query contracts are compatible with the migration columns and
ownership predicates. PostgreSQL remains the canonical source for retrieval
validation.

One integration gap remains:

`DocumentChunk.document_version_id` is optional in the Phase 03 Pydantic model,
while `document_chunks.document_version_id` is mandatory and the Phase 04
indexing path expects a single document version. Persistence must reject or
complete missing version IDs before writing canonical rows or indexing.

Another compatibility concern is `document_versions.page_count`:

- The migration requires a positive non-null value.
- The Phase 03 validation model allows `page_or_slide_count` to be `None`,
  especially for DOCX where a true page count may not be known.

The persistence contract must explicitly define whether DOCX stores a logical
unit count, a computed page count, or a nullable page count. Until resolved,
DOCX persistence is not fully validated.

## Processing-job review

### Result: PASSED for required fields; PARTIALLY PASSED for state enforcement

Implemented correctly:

- Unique idempotency key.
- Attempt-count and maximum-attempt constraints.
- Queue status allowlist.
- Lease and worker fields.
- Retryable and terminal failure states.
- Partial unique index for active jobs.
- Required query indexes.

The schema does not require a running job to have a worker, lock time or lease,
nor does it require terminal states to have `finished_at`. These transitions
can be enforced by the worker claim/update transaction, but the worker
implementation must be treated as part of the integrity boundary.

## Clean-database safety

### Result: PASSED by inspection; SQL execution NOT TESTED

On a clean Supabase database with the expected `auth`, `auth.users`,
`authenticated`, `anon` and `service_role` objects, the dependency order is
coherent.

The migration is not safe against an unknown pre-existing schema because:

- The canonical migration uses `CREATE TABLE` without `IF NOT EXISTS`.
- The Phase 08 migration uses `CREATE TABLE IF NOT EXISTS`, which can conceal
  an incompatible pre-existing table before later statements fail or operate
  against the wrong shape.
- The remote schema has not been inspected in this review.

This fail-fast behavior is preferable to silently reusing an incompatible
document schema, but the target project must be checked before application.

## Test results

### Structural tests

The existing migration structure tests were executed:

- Result: **PASSED**
- `7 passed`
- One pytest cache permission warning on Windows

### PostgreSQL execution

- Result: **NOT TESTED**
- `psql` was not installed.
- Docker was installed, but the Docker engine was not running.
- No local PostgreSQL validation database was started.

### Remote database

- Result: **NOT TESTED**
- No Supabase schema inspection or migration application was performed.
- `supabase db push` and `supabase db reset` were not run.

## Recommended correction order

1. Restrict student document updates and reserve status/current-version/
   deletion transitions for trusted server operations.
2. Add ready, non-deleted and indexed checks to citation persistence.
3. Resolve the DOCX `page_count` contract before applying the migration.
4. Make the Phase 03-to-database contract require a non-null version ID.
5. Harden `SECURITY DEFINER` search paths and explicitly revoke `PUBLIC`
   privileges where applicable.
6. Validate migration execution in an isolated local Supabase/PostgreSQL
   environment.
7. Inspect the remote schema for conflicts, then obtain project-owner approval
   before any remote migration action.

## Files modified

Created only:

- `docs/development/phase-08-stage-01.3-migration-review.md`

No migration, application source, authentication configuration, remote
database, or completed Phase 01–07 service was modified.

## Final recommendation

**NEEDS FIXES**

The migration structure is coherent and compatible with the Phase 08 foreign
keys on a clean Supabase database, but the authorization boundary around
document lifecycle fields and the citation evidence-state validation must be
corrected before approval. PostgreSQL execution and remote schema status remain
unverified.
