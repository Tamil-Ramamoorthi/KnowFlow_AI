-- KnowFlow AI canonical document schema.
--
-- Migration order:
--   202612130001_phase02_profiles.sql
--   2026121300015_canonical_document_schema.sql
--   202612130002_phase08_conversations.sql
--
-- This migration is intentionally local and unapplied to remote Supabase.
-- PostgreSQL is canonical for document metadata, extracted chunks and
-- processing state. ChromaDB is a derived retrieval index.

do $$
begin
  if to_regclass('public.profiles') is null then
    raise exception using
      errcode = '3F000',
      message = 'Canonical document schema requires public.profiles',
      hint = 'Apply the Phase 02 profiles migration first.';
  end if;
end;
$$;

create table public.documents (
  id uuid primary key default gen_random_uuid(),
  owner_id uuid not null references public.profiles(id) on delete cascade,
  title text not null,
  original_filename text not null,
  mime_type text not null,
  status text not null default 'uploaded',
  current_version_id uuid,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  deleted_at timestamptz,
  constraint documents_title_length
    check (char_length(btrim(title)) between 1 and 200),
  constraint documents_filename_length
    check (char_length(btrim(original_filename)) between 1 and 255),
  constraint documents_filename_no_path
    check (position('/' in original_filename) = 0 and position(chr(92) in original_filename) = 0),
  constraint documents_mime_type_check
    check (mime_type in (
      'application/pdf',
      'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
      'application/vnd.openxmlformats-officedocument.presentationml.presentation'
    )),
  constraint documents_status_check
    check (status in ('uploaded', 'validating', 'processing', 'ready', 'failed', 'deleted')),
  constraint documents_deleted_status_check
    check ((deleted_at is null and status <> 'deleted') or (deleted_at is not null and status = 'deleted'))
);

create table public.document_versions (
  id uuid primary key default gen_random_uuid(),
  document_id uuid not null references public.documents(id) on delete cascade,
  version_number integer not null,
  content_sha256 text not null,
  storage_bucket text not null,
  storage_path text not null,
  source_format text not null,
  byte_size bigint not null,
  -- DOCX does not expose a reliable physical page count in the Phase 03
  -- parser. PDF/PPTX persist their validated physical page/slide count;
  -- DOCX persists NULL rather than an invented page count.
  page_count integer,
  extraction_method text not null,
  created_by uuid references public.profiles(id) on delete set null,
  created_at timestamptz not null default now(),
  constraint document_versions_version_number_check
    check (version_number > 0),
  constraint document_versions_content_sha256_check
    check (content_sha256 ~ '^[0-9a-f]{64}$'),
  constraint document_versions_storage_bucket_check
    check (char_length(btrim(storage_bucket)) between 1 and 100),
  constraint document_versions_storage_path_check
    check (char_length(btrim(storage_path)) between 1 and 1024),
  constraint document_versions_source_format_check
    check (source_format in ('pdf', 'docx', 'pptx')),
  constraint document_versions_byte_size_check
    check (byte_size > 0 and byte_size <= 26214400),
  constraint document_versions_page_count_check
    check (
      (source_format = 'docx' and page_count is null)
      or (source_format in ('pdf', 'pptx') and page_count > 0 and page_count <= 200)
    ),
  constraint document_versions_extraction_method_check
    check (char_length(btrim(extraction_method)) between 1 and 100),
  constraint document_versions_document_number_unique
    unique (document_id, version_number),
  constraint document_versions_document_hash_unique
    unique (document_id, content_sha256),
  constraint document_versions_document_id_unique
    unique (document_id, id)
);

create table public.document_chunks (
  id uuid primary key,
  document_version_id uuid not null references public.document_versions(id) on delete cascade,
  chunk_index integer not null,
  source_location jsonb not null,
  heading_path jsonb not null default '[]'::jsonb,
  content text not null,
  content_sha256 text not null,
  token_count integer not null,
  embedding_model text not null,
  embedding_dimension integer not null,
  chroma_collection text not null,
  chroma_id text not null,
  search_vector tsvector,
  index_status text not null default 'pending',
  created_at timestamptz not null default now(),
  constraint document_chunks_index_check
    check (chunk_index >= 0),
  constraint document_chunks_source_location_check
    check (
      jsonb_typeof(source_location) = 'object'
      and source_location ? 'type'
      and source_location ? 'display'
      and source_location->>'type' in ('pdf_page', 'pptx_slide', 'docx_section_paragraph')
    ),
  constraint document_chunks_heading_path_check
    check (jsonb_typeof(heading_path) = 'array'),
  constraint document_chunks_content_check
    check (char_length(btrim(content)) > 0),
  constraint document_chunks_content_sha256_check
    check (content_sha256 ~ '^[0-9a-f]{64}$'),
  constraint document_chunks_token_count_check
    check (token_count > 0),
  constraint document_chunks_embedding_model_check
    check (char_length(btrim(embedding_model)) between 1 and 200),
  constraint document_chunks_embedding_dimension_check
    check (embedding_dimension > 0),
  constraint document_chunks_chroma_collection_check
    check (char_length(btrim(chroma_collection)) between 1 and 200),
  constraint document_chunks_chroma_id_check
    check (chroma_id = 'chunk:' || id::text),
  constraint document_chunks_index_status_check
    check (index_status in ('pending', 'indexing', 'indexed', 'failed', 'stale')),
  constraint document_chunks_version_index_unique
    unique (document_version_id, chunk_index),
  constraint document_chunks_chroma_identity_unique
    unique (chroma_collection, chroma_id)
);

create table public.document_processing_jobs (
  id uuid primary key default gen_random_uuid(),
  document_version_id uuid not null references public.document_versions(id) on delete cascade,
  requested_by uuid references public.profiles(id) on delete set null,
  job_type text not null,
  idempotency_key text not null,
  status text not null default 'queued',
  attempt_count integer not null default 0,
  max_attempts integer not null default 5,
  available_at timestamptz not null default now(),
  worker_id text,
  locked_at timestamptz,
  lease_expires_at timestamptz,
  heartbeat_at timestamptz,
  error_code text,
  error_message text,
  created_at timestamptz not null default now(),
  started_at timestamptz,
  finished_at timestamptz,
  constraint document_processing_jobs_job_type_check
    check (char_length(btrim(job_type)) between 1 and 100),
  constraint document_processing_jobs_idempotency_key_check
    check (char_length(btrim(idempotency_key)) between 1 and 255),
  constraint document_processing_jobs_status_check
    check (status in ('queued', 'running', 'succeeded', 'retryable_failed', 'dead_letter', 'cancelled')),
  constraint document_processing_jobs_attempt_count_check
    check (attempt_count >= 0 and attempt_count <= max_attempts),
  constraint document_processing_jobs_max_attempts_check
    check (max_attempts > 0),
  constraint document_processing_jobs_lease_check
    check (lease_expires_at is null or locked_at is null or lease_expires_at >= locked_at),
  constraint document_processing_jobs_finished_state_check
    check (finished_at is null or status in ('succeeded', 'dead_letter', 'cancelled')),
  constraint document_processing_jobs_idempotency_unique
    unique (idempotency_key)
);

-- The direct foreign key gives current_version_id normal FK behavior. The
-- trigger below adds the cross-column rule that the selected version belongs
-- to the same logical document. It is deferrable so document/version creation
-- can be committed as one transaction.
alter table public.documents
  add constraint documents_current_version_id_fk
  foreign key (current_version_id)
  references public.document_versions(id)
  on delete set null
  deferrable initially deferred;

create or replace function public.set_document_system_columns()
returns trigger
language plpgsql
security invoker
set search_path = pg_catalog
as $$
begin
  if tg_op = 'UPDATE' then
    new.id = old.id;
    new.owner_id = old.owner_id;
    new.created_at = old.created_at;
  else
    new.created_at = now();
  end if;
  new.updated_at = now();
  return new;
end;
$$;

create or replace function public.validate_document_current_version()
returns trigger
language plpgsql
security invoker
set search_path = pg_catalog
as $$
declare
  version_document_id uuid;
begin
  if new.current_version_id is null then
    return new;
  end if;

  select dv.document_id
    into version_document_id
    from public.document_versions dv
   where dv.id = new.current_version_id;

  if version_document_id is distinct from new.id then
    raise exception using
      errcode = '23514',
      message = 'documents.current_version_id must reference a version of the same document';
  end if;
  return new;
end;
$$;

create or replace function public.prevent_document_version_mutation()
returns trigger
language plpgsql
security invoker
set search_path = pg_catalog
as $$
begin
  raise exception using
    errcode = '55000',
    message = 'document_versions are immutable; create a new version instead of updating one';
end;
$$;

create or replace function public.set_document_chunk_search_vector()
returns trigger
language plpgsql
security invoker
set search_path = pg_catalog
as $$
begin
  if tg_op = 'UPDATE' then
    new.id = old.id;
    new.document_version_id = old.document_version_id;
    new.chunk_index = old.chunk_index;
    new.source_location = old.source_location;
    new.heading_path = old.heading_path;
    new.content = old.content;
    new.content_sha256 = old.content_sha256;
    new.token_count = old.token_count;
    new.created_at = old.created_at;
  end if;
  new.search_vector = to_tsvector('simple'::regconfig, new.content);
  return new;
end;
$$;

revoke all on function public.set_document_system_columns() from public;
revoke all on function public.validate_document_current_version() from public;
revoke all on function public.prevent_document_version_mutation() from public;
revoke all on function public.set_document_chunk_search_vector() from public;

drop trigger if exists documents_set_system_columns on public.documents;
create trigger documents_set_system_columns
before insert or update on public.documents
for each row execute function public.set_document_system_columns();

drop trigger if exists documents_validate_current_version on public.documents;
create constraint trigger documents_validate_current_version
after insert or update of current_version_id on public.documents
deferrable initially deferred
for each row execute function public.validate_document_current_version();

drop trigger if exists document_versions_prevent_mutation on public.document_versions;
create trigger document_versions_prevent_mutation
before update on public.document_versions
for each row execute function public.prevent_document_version_mutation();

drop trigger if exists document_chunks_set_search_vector on public.document_chunks;
create trigger document_chunks_set_search_vector
before insert or update on public.document_chunks
for each row execute function public.set_document_chunk_search_vector();

create index documents_owner_updated_idx
  on public.documents (owner_id, updated_at desc, id);

create index documents_owner_status_idx
  on public.documents (owner_id, status);

create index documents_current_version_idx
  on public.documents (current_version_id);

create index document_versions_document_version_idx
  on public.document_versions (document_id, version_number desc);

create index document_chunks_version_status_idx
  on public.document_chunks (document_version_id, index_status);

create index document_chunks_search_vector_idx
  on public.document_chunks using gin (search_vector);

create index document_processing_jobs_claim_idx
  on public.document_processing_jobs (status, available_at, id);

create index document_processing_jobs_lease_idx
  on public.document_processing_jobs (status, lease_expires_at);

create index document_processing_jobs_version_type_idx
  on public.document_processing_jobs (document_version_id, job_type);

create unique index document_processing_jobs_active_unique_idx
  on public.document_processing_jobs (document_version_id, job_type)
  where status in ('queued', 'running', 'retryable_failed');

comment on table public.documents is
  'Canonical logical document metadata owned by a student; application deletion is soft.';
comment on table public.document_versions is
  'Immutable document source snapshots and processing identities.';
comment on table public.document_chunks is
  'Canonical extracted chunks; ChromaDB fields are a derived index reference.';
comment on table public.document_processing_jobs is
  'PostgreSQL-backed processing queue with idempotency, lease and retry state.';
comment on column public.documents.current_version_id is
  'Pinned current version; validated to belong to this same document.';
comment on column public.document_chunks.source_location is
  'Format-neutral JSON location: PDF page, PPTX slide, or DOCX section/paragraph.';
comment on column public.document_chunks.chroma_id is
  'Stable derived vector identifier in the form chunk:<document_chunks.id>.';

alter table public.documents enable row level security;
alter table public.document_versions enable row level security;
alter table public.document_chunks enable row level security;
alter table public.document_processing_jobs enable row level security;

revoke all on table public.documents, public.document_versions,
  public.document_chunks, public.document_processing_jobs from public, anon;

-- Students may create document metadata and rename their own documents. The
-- lifecycle columns remain service-role-only: status, current_version_id and
-- deleted_at cannot be supplied by an authenticated update.
grant select on table public.documents to authenticated;
grant insert (owner_id, title, original_filename, mime_type) on table public.documents to authenticated;
grant update (title) on table public.documents to authenticated;
grant select on table public.document_versions to authenticated;
grant select on table public.document_chunks to authenticated;
grant select on table public.document_processing_jobs to authenticated;

-- Trusted API/worker operations retain full canonical-table access while RLS
-- continues to protect all non-service callers.
grant all on table public.documents, public.document_versions,
  public.document_chunks, public.document_processing_jobs to service_role;

drop policy if exists documents_select_own on public.documents;
create policy documents_select_own
on public.documents for select
to authenticated
using (owner_id = (select auth.uid()) and deleted_at is null);

drop policy if exists documents_insert_own on public.documents;
create policy documents_insert_own
on public.documents for insert
to authenticated
with check (owner_id = (select auth.uid()) and deleted_at is null);

drop policy if exists documents_update_own on public.documents;
create policy documents_update_own
on public.documents for update
to authenticated
using (owner_id = (select auth.uid()))
with check (owner_id = (select auth.uid()) and deleted_at is null);

drop policy if exists document_versions_select_own on public.document_versions;
create policy document_versions_select_own
on public.document_versions for select
to authenticated
using (
  exists (
    select 1
      from public.documents d
     where d.id = document_versions.document_id
       and d.owner_id = (select auth.uid())
       and d.deleted_at is null
  )
);

drop policy if exists document_chunks_select_own on public.document_chunks;
create policy document_chunks_select_own
on public.document_chunks for select
to authenticated
using (
  exists (
    select 1
      from public.document_versions dv
      join public.documents d on d.id = dv.document_id
     where dv.id = document_chunks.document_version_id
       and d.owner_id = (select auth.uid())
       and d.deleted_at is null
       and d.status = 'ready'
       and document_chunks.index_status = 'indexed'
  )
);

drop policy if exists document_processing_jobs_select_own on public.document_processing_jobs;
create policy document_processing_jobs_select_own
on public.document_processing_jobs for select
to authenticated
using (
  exists (
    select 1
      from public.document_versions dv
      join public.documents d on d.id = dv.document_id
     where dv.id = document_processing_jobs.document_version_id
       and d.owner_id = (select auth.uid())
       and d.deleted_at is null
  )
);

-- There are intentionally no student INSERT/UPDATE/DELETE policies for
-- versions, chunks, or processing jobs. Trusted backend/worker operations
-- use the service role and must still perform explicit ownership validation.
