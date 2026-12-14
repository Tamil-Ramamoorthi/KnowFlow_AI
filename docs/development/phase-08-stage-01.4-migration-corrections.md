# Phase 08 Stage 01.4: Migration Corrections

## Scope

This stage corrects the approval blockers identified in
`phase-08-stage-01.3-migration-review.md`.

No Supabase migration was pushed, reset, or applied remotely. No remote
database data was inspected or changed. No environment secrets were printed.
Phase 08 Stage 02 was not started.

## Issue corrections

### 1. Document ownership and update security

Updated `2026121300015_canonical_document_schema.sql` so authenticated
students can:

- insert only document ownership and presentation/upload metadata;
- update only `title`;
- continue to read only their own non-deleted documents.

The authenticated role no longer receives table-wide document UPDATE
privileges. Consequently, `status`, `current_version_id`, and `deleted_at`
cannot be modified through the student role. The existing owner RLS predicate
remains in place, and the update policy now also requires a non-deleted row.
Trusted `service_role` operations retain full canonical-table privileges for
processing, current-version changes, and soft deletion.

### 2. Citation validation

Updated `validate_message_citation_source()` in
`202612130002_phase08_conversations.sql` to require, in the canonical
PostgreSQL lookup:

- the cited document is `ready`;
- `documents.deleted_at IS NULL`;
- the cited chunk has `index_status = 'indexed'`;
- the chunk's version belongs to the cited document;
- the submitted document and version IDs match the canonical chunk identity.

Canonical source location and embedding metadata continue to be overwritten
from PostgreSQL. Chroma remains non-authoritative for citation persistence.

### 3. DOCX page-count contract

Changed `document_versions.page_count` to nullable with a format-aware check:

- PDF and PPTX require a positive count from validated physical pages/slides;
- DOCX requires `NULL`, because Phase 03 does not calculate physical DOCX
  pagination and must not invent one.

Updated the Phase 03, database-design, and API contracts accordingly. Tests
now verify PDF/PPTX counts, DOCX `None`, and the migration constraint shape.

### 4. Required document version IDs

Made `document_version_id` required for `DocumentChunk`, `VectorRecord`,
`IndexingResult`, and `ChromaQueryCandidate`. `DocumentProcessingService` and
`DocumentChunker` now require a version ID, deterministic chunk IDs no longer
have an `unversioned` fallback, and Chroma write/parse paths reject missing
version metadata. Indexing also has a runtime guard before persistence.

Phase 03 and Phase 04 documentation now state that the immutable version row
must be created first and its non-null ID passed through processing and
indexing. Optional version filters remain only on document-wide Chroma
read/delete helpers; no canonical write or indexing record accepts a missing
version ID.

### 5. Security hardening

Reviewed the security-sensitive migration objects and applied these changes:

- all Phase 08 `SECURITY DEFINER` functions use `SET search_path = pg_catalog`;
- public database objects are schema-qualified in those functions;
- PUBLIC and `anon` table privileges are explicitly revoked for profiles,
  canonical document tables, and Phase 08 tables;
- trusted `service_role` table privileges are explicitly retained;
- existing PUBLIC function revocations remain in place;
- the Phase 02 profile trigger already used the restricted `pg_catalog` search
  path and now has explicit PUBLIC revocation on its table.

## Files changed

Migrations:

- `supabase/migrations/202612130001_phase02_profiles.sql`
- `supabase/migrations/2026121300015_canonical_document_schema.sql`
- `supabase/migrations/202612130002_phase08_conversations.sql`

Backend contracts and indexing:

- `backend/app/schemas/documents.py`
- `backend/app/schemas/embeddings.py`
- `backend/app/schemas/retrieval.py`
- `backend/app/ingestion/service.py`
- `backend/app/ingestion/chunking.py`
- `backend/app/embeddings/indexing.py`
- `backend/app/integrations/chroma/repository.py`

Tests:

- `backend/tests/unit/test_document_schema_migration_structure.py`
- `backend/tests/unit/test_phase08_migration_structure.py`
- `backend/tests/unit/documents/test_ingestion.py`
- `backend/tests/unit/embeddings/test_chroma_indexing.py`
- `backend/tests/unit/retrieval/test_chroma_query.py`

Documentation:

- `docs/development/phase-03-document-processing.md`
- `docs/development/phase-04-embeddings-vector-database.md`
- `docs/architecture/database-design.md`
- `docs/architecture/api-architecture.md`
- this report

## Test results

Passed:

- focused migration, ingestion, Chroma metadata, and retrieval correction
  tests: `24 passed, 3 deselected`;
- backend unit suite excluding the three tests requiring the blocked Chroma
  temp fixture: `64 passed`;
- `python -m compileall -q app`;
- manual whitespace and merge-conflict-marker scan: passed.

The three excluded Chroma indexing tests did not reach assertions. Their
pytest `tmp_path` fixture failed during setup with Windows `WinError 5`
against the existing `C:\Users\tamil\AppData\Local\Temp\pytest-of-tamil`
directory. A workspace-local `--basetemp` rerun hit the same ACL issue during
pytest cleanup. This is an existing test-environment failure, not a reported
application assertion failure.

`git diff --check` could not be executed because `C:\PROJECT\KnowFlow-AI` is
not a Git working tree. The manual whitespace scan passed.

PostgreSQL execution was not performed because no local PostgreSQL/Supabase
database was available. No `supabase db push` or `supabase db reset` was run.

## Migration compatibility

The existing migration filenames and clean-database order are unchanged:

1. Phase 02 profiles;
2. canonical document schema;
3. Phase 08 conversations and evidence.

The canonical foreign keys and Phase 08 composite version relationship remain
compatible. The `page_count` contract is intentionally changed before any
remote application: PDF/PPTX rows remain accurate, while DOCX rows must use
`NULL`. Existing application callers that omitted a version ID must now create
or obtain the immutable version row first.

## Remaining limitations

- SQL execution against PostgreSQL remains pending isolated migration
  validation.
- The remote schema has not been inspected, per the no-remote-change scope.
- The three Chroma indexing tests require a corrected Windows pytest temp
  directory ACL or an approved alternate test environment.
- The database validates page-count shape and citation state, while detailed
  source-location semantics and content-hash recomputation remain application
  responsibilities as documented in the Stage 01.3 review.

## Final status

**READY FOR RE-REVIEW**

Project-owner approval is required before any remote migration action.
