# Phase 08 Stage 01.2: Canonical Document Database Schema

## Status

Implemented as a local migration only. It has not been applied to remote
Supabase and no production data was inspected or changed.

## Migration order

The migration is intentionally ordered between the existing Phase 02 and
Phase 08 migrations:

1. `202612130001_phase02_profiles.sql`
2. `2026121300015_canonical_document_schema.sql`
3. `202612130002_phase08_conversations.sql`

The intermediate numeric version preserves the existing migration filenames
without renaming or editing them.

## Tables

- `documents`: student-owned logical document metadata and soft-delete state.
- `document_versions`: immutable source snapshots, storage identity and
  version numbers.
- `document_chunks`: canonical extracted text, source locations, hashes,
  embedding metadata and derived Chroma identity.
- `document_processing_jobs`: PostgreSQL-backed queue state, idempotency,
  leases, retries and terminal failure tracking.

`document_versions(document_id, id)` is unique so Phase 08 can safely pin a
version with its logical document using a composite foreign key. A document's
`current_version_id` has both a normal deferred foreign key and a deferred
same-document trigger validation.

## Security model

All four tables have RLS enabled. Students can read only non-deleted rows
owned by `auth.uid()`; chunks additionally require a ready document and an
indexed status. Student writes are intentionally limited to logical document
creation/update. Version, chunk and processing-job mutations are reserved for
trusted backend/worker operations using the service role, with explicit
ownership checks still required in application code.

The service role is not exposed to the frontend. ChromaDB remains a derived
index and is never an authorization source.

## Integrity and recovery

Document versions are immutable. Chunk identity/content fields are protected
by a trigger while index metadata and index status may be reconciled. Chunk
IDs remain UUIDs and their Chroma IDs must be `chunk:<uuid>`. Processing jobs
have unique idempotency keys, one active job per version/job type, retry and
lease fields, and terminal failure states.

The canonical source of truth for rebuilding Chroma is PostgreSQL rows with
`index_status = 'indexed'` (or rows selected by a controlled reconciliation
workflow). Applying this migration does not create or rebuild any vector
index.

## Rollback considerations

Do not run a destructive rollback against a populated environment without a
separate data-retention decision. If this migration must be reverted before
Phase 08 is applied, the reverse operation would remove the four new tables,
their policies, triggers and indexes in dependency order. Remote rollback is
out of scope for this stage.

## Review commands

The migration is intended for review and local SQL validation. Do not use
`supabase db push` or `supabase db reset` for this stage. Apply it only after
project-owner approval and after confirming the target Supabase schema is
empty of conflicting document tables.
