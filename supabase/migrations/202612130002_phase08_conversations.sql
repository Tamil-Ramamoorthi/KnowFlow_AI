-- KnowFlow AI Phase 08, Stage 01: conversation and evidence persistence.
--
-- This migration intentionally depends on the approved canonical document
-- schema. It must not be applied until public.documents,
-- public.document_versions, and public.document_chunks exist with the
-- columns documented in docs/architecture/database-design.md.
--
-- The prerequisite guard runs before any Phase 08 table is created so a
-- partially migrated database cannot be left behind.

do $$
declare
  missing_tables text[] := array[]::text[];
begin
  if to_regclass('public.profiles') is null then
    missing_tables := array_append(missing_tables, 'public.profiles');
  end if;
  if to_regclass('public.documents') is null then
    missing_tables := array_append(missing_tables, 'public.documents');
  end if;
  if to_regclass('public.document_versions') is null then
    missing_tables := array_append(missing_tables, 'public.document_versions');
  end if;
  if to_regclass('public.document_chunks') is null then
    missing_tables := array_append(missing_tables, 'public.document_chunks');
  end if;

  if coalesce(array_length(missing_tables, 1), 0) > 0 then
    raise exception using
      errcode = '3F000',
      message = 'Phase 08 migration prerequisites are missing',
      detail = array_to_string(missing_tables, ', '),
      hint = 'Apply the canonical profile and document-schema migrations first; this migration was not partially applied.';
  end if;
end;
$$;

create table if not exists public.conversations (
  id uuid primary key default gen_random_uuid(),
  owner_id uuid not null references public.profiles(id) on delete cascade,
  title text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  archived_at timestamptz,
  constraint conversations_title_length
    check (title is null or char_length(btrim(title)) between 1 and 200)
);

create table if not exists public.conversation_documents (
  conversation_id uuid not null references public.conversations(id) on delete cascade,
  document_id uuid not null references public.documents(id) on delete restrict,
  document_version_id uuid not null,
  created_at timestamptz not null default now(),
  primary key (conversation_id, document_id),
  constraint conversation_documents_version_fk
    foreign key (document_id, document_version_id)
    references public.document_versions(document_id, id)
    on delete restrict
);

create table if not exists public.messages (
  id uuid primary key default gen_random_uuid(),
  conversation_id uuid not null references public.conversations(id) on delete cascade,
  owner_id uuid not null references public.profiles(id) on delete cascade,
  role text not null,
  status text not null default 'pending',
  content text not null,
  mode text,
  grounding_class text,
  grounding_score numeric,
  model_name text,
  verification_report jsonb,
  latency_ms integer,
  request_idempotency_key text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  constraint messages_role_check
    check (role in ('user', 'assistant')),
  constraint messages_status_check
    check (status in ('pending', 'completed', 'failed', 'cancelled')),
  constraint messages_mode_check
    check (mode is null or mode in ('normal', 'think')),
  constraint messages_grounding_class_check
    check (grounding_class is null or grounding_class in ('high', 'moderate', 'low', 'insufficient')),
  constraint messages_grounding_score_check
    check (grounding_score is null or (grounding_score >= 0 and grounding_score <= 1)),
  constraint messages_latency_check
    check (latency_ms is null or latency_ms >= 0),
  constraint messages_request_key_length
    check (request_idempotency_key is null or char_length(request_idempotency_key) between 1 and 100)
);

create table if not exists public.message_claims (
  id uuid primary key default gen_random_uuid(),
  message_id uuid not null references public.messages(id) on delete cascade,
  claim_index integer not null,
  claim_text text not null,
  claim_type text not null default 'material',
  support_status text not null,
  verification_reason text,
  created_at timestamptz not null default now(),
  constraint message_claims_index_check
    check (claim_index >= 0),
  constraint message_claims_support_status_check
    check (support_status in ('SUPPORTED', 'PARTIALLY_SUPPORTED', 'UNSUPPORTED', 'CONTRADICTED', 'INSUFFICIENT_EVIDENCE')),
  constraint message_claims_unique_index
    unique (message_id, claim_index)
);

create table if not exists public.message_citations (
  id uuid primary key default gen_random_uuid(),
  message_id uuid not null references public.messages(id) on delete cascade,
  document_id uuid not null references public.documents(id) on delete restrict,
  document_version_id uuid not null references public.document_versions(id) on delete restrict,
  chunk_id uuid not null references public.document_chunks(id) on delete restrict,
  citation_label text not null,
  source_location jsonb not null,
  source_snapshot jsonb not null,
  evidence_metadata jsonb not null default '{}'::jsonb,
  quoted_text text,
  retrieval_score numeric,
  created_at timestamptz not null default now(),
  constraint message_citations_label_check
    check (citation_label ~ '^[A-Za-z][A-Za-z0-9_-]{0,31}$'),
  constraint message_citations_score_check
    check (retrieval_score is null or (retrieval_score >= 0 and retrieval_score <= 1)),
  constraint message_citations_unique_label
    unique (message_id, citation_label)
);

create table if not exists public.message_claim_citations (
  claim_id uuid not null references public.message_claims(id) on delete cascade,
  citation_id uuid not null references public.message_citations(id) on delete cascade,
  support_role text not null,
  primary key (claim_id, citation_id),
  constraint message_claim_citations_support_role_check
    check (support_role in ('primary', 'supporting', 'contradicting'))
);

comment on table public.conversations is 'Authenticated student-owned conversation metadata.';
comment on table public.conversation_documents is 'Conversation document scope with an immutable pinned version.';
comment on table public.messages is 'User and assistant message lifecycle records.';
comment on table public.message_claims is 'Persisted assistant claims and verification classifications.';
comment on table public.message_citations is 'PostgreSQL-validated evidence snapshots; Chroma is never authoritative here.';
comment on table public.message_claim_citations is 'Claim-to-citation support and contradiction mappings.';

create index if not exists conversations_owner_updated_idx
  on public.conversations (owner_id, updated_at desc, id);

create index if not exists conversation_documents_document_idx
  on public.conversation_documents (document_id, document_version_id);

create index if not exists messages_conversation_created_idx
  on public.messages (conversation_id, created_at, id);

create index if not exists messages_owner_created_idx
  on public.messages (owner_id, created_at desc, id);

create unique index if not exists messages_conversation_request_key_idx
  on public.messages (conversation_id, request_idempotency_key)
  where request_idempotency_key is not null;

create index if not exists message_claims_message_idx
  on public.message_claims (message_id, claim_index);

create index if not exists message_citations_message_idx
  on public.message_citations (message_id);

create index if not exists message_citations_chunk_idx
  on public.message_citations (chunk_id);

create index if not exists message_claim_citations_citation_idx
  on public.message_claim_citations (citation_id);

create or replace function public.set_conversation_system_columns()
returns trigger
language plpgsql
security definer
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

create or replace function public.set_message_owner_and_system_columns()
returns trigger
language plpgsql
security definer
set search_path = pg_catalog
as $$
declare
  conversation_owner uuid;
begin
  select c.owner_id
    into conversation_owner
    from public.conversations c
   where c.id = new.conversation_id;

  if conversation_owner is null then
    raise exception using
      errcode = '23503',
      message = 'Message conversation does not exist';
  end if;

  new.owner_id = conversation_owner;
  if tg_op = 'UPDATE' then
    new.id = old.id;
    new.created_at = old.created_at;
  else
    new.created_at = now();
  end if;
  if new.role = 'user' then
    new.status = 'completed';
    new.grounding_class = null;
    new.grounding_score = null;
    new.model_name = null;
    new.verification_report = null;
    new.latency_ms = null;
  end if;
  new.updated_at = now();
  return new;
end;
$$;

create or replace function public.validate_message_citation_source()
returns trigger
language plpgsql
security definer
set search_path = pg_catalog
as $$
declare
  canonical_document_id uuid;
  canonical_version_id uuid;
  canonical_location jsonb;
  canonical_hash text;
  canonical_model text;
  canonical_dimension integer;
begin
  select dv.document_id,
         dc.document_version_id,
         dc.source_location,
         dc.content_sha256,
         dc.embedding_model,
         dc.embedding_dimension
    into canonical_document_id,
         canonical_version_id,
         canonical_location,
         canonical_hash,
         canonical_model,
         canonical_dimension
    from public.document_chunks dc
    join public.document_versions dv on dv.id = dc.document_version_id
    join public.documents d on d.id = dv.document_id
   where dc.id = new.chunk_id
     and d.status = 'ready'
     and d.deleted_at is null
     and dc.index_status = 'indexed';

  if canonical_document_id is null then
    raise exception using
      errcode = '23503',
      message = 'Citation chunk is not a canonical ready, non-deleted, indexed document chunk';
  end if;

  if new.document_id <> canonical_document_id
     or new.document_version_id <> canonical_version_id then
    raise exception using
      errcode = '23514',
      message = 'Citation document, version and chunk relationship is invalid';
  end if;

  -- Source locations and canonical embedding metadata are database-derived.
  -- This prevents a frontend or model output from inventing source metadata.
  new.source_location = canonical_location;
  new.source_snapshot = jsonb_build_object(
    'document_id', canonical_document_id,
    'document_version_id', canonical_version_id,
    'chunk_id', new.chunk_id,
    'content_sha256', canonical_hash,
    'embedding_model', canonical_model,
    'embedding_dimension', canonical_dimension,
    'source_location', canonical_location
  );
  new.evidence_metadata = coalesce(new.evidence_metadata, '{}'::jsonb)
    || jsonb_build_object(
      'content_sha256', canonical_hash,
      'embedding_model', canonical_model,
      'embedding_dimension', canonical_dimension,
      'canonical_source', 'postgresql'
    );
  return new;
end;
$$;

create or replace function public.validate_message_claim_citation_link()
returns trigger
language plpgsql
security definer
set search_path = pg_catalog
as $$
declare
  claim_message_id uuid;
  citation_message_id uuid;
begin
  select mc.message_id into claim_message_id
    from public.message_claims mc
   where mc.id = new.claim_id;
  select citation.message_id into citation_message_id
    from public.message_citations citation
   where citation.id = new.citation_id;

  if claim_message_id is null or citation_message_id is null then
    raise exception using
      errcode = '23503',
      message = 'Claim or citation does not exist';
  end if;
  if claim_message_id <> citation_message_id then
    raise exception using
      errcode = '23514',
      message = 'Claim and citation must belong to the same message';
  end if;
  return new;
end;
$$;

revoke all on function public.set_conversation_system_columns() from public;
revoke all on function public.set_message_owner_and_system_columns() from public;
revoke all on function public.validate_message_citation_source() from public;
revoke all on function public.validate_message_claim_citation_link() from public;

drop trigger if exists conversations_set_system_columns on public.conversations;
create trigger conversations_set_system_columns
before insert or update on public.conversations
for each row execute function public.set_conversation_system_columns();

drop trigger if exists messages_set_owner_and_system_columns on public.messages;
create trigger messages_set_owner_and_system_columns
before insert or update on public.messages
for each row execute function public.set_message_owner_and_system_columns();

drop trigger if exists message_citations_validate_source on public.message_citations;
create trigger message_citations_validate_source
before insert or update on public.message_citations
for each row execute function public.validate_message_citation_source();

drop trigger if exists message_claim_citations_validate_link on public.message_claim_citations;
create trigger message_claim_citations_validate_link
before insert or update on public.message_claim_citations
for each row execute function public.validate_message_claim_citation_link();

-- RLS is enabled on every Phase 08 table. Trusted backend/worker operations
-- use the Supabase service role and must still perform explicit ownership
-- checks in application code.
alter table public.conversations enable row level security;
alter table public.conversation_documents enable row level security;
alter table public.messages enable row level security;
alter table public.message_claims enable row level security;
alter table public.message_citations enable row level security;
alter table public.message_claim_citations enable row level security;

revoke all on table public.conversations from public, anon;
revoke all on table public.conversation_documents from public, anon;
revoke all on table public.messages from public, anon;
revoke all on table public.message_claims from public, anon;
revoke all on table public.message_citations from public, anon;
revoke all on table public.message_claim_citations from public, anon;

grant select, insert, update, delete on table public.conversations to authenticated;
grant select, insert, delete on table public.conversation_documents to authenticated;
grant select, insert on table public.messages to authenticated;
grant select on table public.message_claims to authenticated;
grant select on table public.message_citations to authenticated;
grant select on table public.message_claim_citations to authenticated;
grant all on table public.conversations, public.conversation_documents,
  public.messages, public.message_claims, public.message_citations,
  public.message_claim_citations to service_role;

drop policy if exists conversations_select_own on public.conversations;
create policy conversations_select_own
on public.conversations for select
to authenticated
using (owner_id = (select auth.uid()));

drop policy if exists conversations_insert_own on public.conversations;
create policy conversations_insert_own
on public.conversations for insert
to authenticated
with check (owner_id = (select auth.uid()));

drop policy if exists conversations_update_own on public.conversations;
create policy conversations_update_own
on public.conversations for update
to authenticated
using (owner_id = (select auth.uid()))
with check (owner_id = (select auth.uid()));

drop policy if exists conversations_delete_own on public.conversations;
create policy conversations_delete_own
on public.conversations for delete
to authenticated
using (owner_id = (select auth.uid()));

drop policy if exists conversation_documents_select_own on public.conversation_documents;
create policy conversation_documents_select_own
on public.conversation_documents for select
to authenticated
using (
  exists (
    select 1
      from public.conversations c
      join public.documents d on d.id = conversation_documents.document_id
     where c.id = conversation_documents.conversation_id
       and c.owner_id = (select auth.uid())
       and d.owner_id = (select auth.uid())
       and d.status = 'ready'
       and d.deleted_at is null
  )
);

drop policy if exists conversation_documents_insert_own on public.conversation_documents;
create policy conversation_documents_insert_own
on public.conversation_documents for insert
to authenticated
with check (
  exists (
    select 1
      from public.conversations c
      join public.documents d on d.id = conversation_documents.document_id
      join public.document_versions dv
        on dv.id = conversation_documents.document_version_id
       and dv.document_id = conversation_documents.document_id
     where c.id = conversation_documents.conversation_id
       and c.owner_id = (select auth.uid())
       and d.owner_id = (select auth.uid())
       and d.status = 'ready'
       and d.deleted_at is null
  )
);

drop policy if exists conversation_documents_delete_own on public.conversation_documents;
create policy conversation_documents_delete_own
on public.conversation_documents for delete
to authenticated
using (
  exists (
    select 1
      from public.conversations c
     where c.id = conversation_documents.conversation_id
       and c.owner_id = (select auth.uid())
  )
);

drop policy if exists messages_select_own on public.messages;
create policy messages_select_own
on public.messages for select
to authenticated
using (
  owner_id = (select auth.uid())
  and exists (
    select 1 from public.conversations c
     where c.id = messages.conversation_id
       and c.owner_id = (select auth.uid())
  )
);

drop policy if exists messages_insert_user_own on public.messages;
create policy messages_insert_user_own
on public.messages for insert
to authenticated
with check (
  role = 'user'
  and status = 'completed'
  and grounding_class is null
  and grounding_score is null
  and model_name is null
  and verification_report is null
  and latency_ms is null
  and owner_id = (select auth.uid())
  and exists (
    select 1 from public.conversations c
     where c.id = messages.conversation_id
       and c.owner_id = (select auth.uid())
  )
);

drop policy if exists message_claims_select_own on public.message_claims;
create policy message_claims_select_own
on public.message_claims for select
to authenticated
using (
  exists (
    select 1
      from public.messages m
      join public.conversations c on c.id = m.conversation_id
     where m.id = message_claims.message_id
       and m.owner_id = (select auth.uid())
       and c.owner_id = (select auth.uid())
  )
);

drop policy if exists message_citations_select_own on public.message_citations;
create policy message_citations_select_own
on public.message_citations for select
to authenticated
using (
  exists (
    select 1
      from public.messages m
      join public.conversations c on c.id = m.conversation_id
     where m.id = message_citations.message_id
       and m.owner_id = (select auth.uid())
       and c.owner_id = (select auth.uid())
  )
);

drop policy if exists message_claim_citations_select_own on public.message_claim_citations;
create policy message_claim_citations_select_own
on public.message_claim_citations for select
to authenticated
using (
  exists (
    select 1
      from public.message_claims mc
      join public.messages m on m.id = mc.message_id
      join public.conversations c on c.id = m.conversation_id
     where mc.id = message_claim_citations.claim_id
       and m.owner_id = (select auth.uid())
       and c.owner_id = (select auth.uid())
  )
);

-- There are intentionally no student UPDATE/DELETE policies for messages,
-- claims, citations, or claim-citation mappings. Conversation deletion
-- cascades child records; trusted server workflows persist assistant evidence.
