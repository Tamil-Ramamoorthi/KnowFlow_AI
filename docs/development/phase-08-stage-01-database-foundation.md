# Phase 08 Stage 01 — Database Foundation

## Scope

This stage adds persistent conversation, message, claim, citation, and
claim-to-citation mapping tables. It does not implement backend repositories,
chat routes, streaming, or frontend features.

Migration:

```text
supabase/migrations/202612130002_phase08_conversations.sql
```

## Prerequisites

The migration has an atomic prerequisite guard. Before it can be applied, the
target database must contain:

- `public.profiles` from Phase 02;
- `public.documents` with `id`, `owner_id`, `status`, and `deleted_at`;
- `public.document_versions` with `id` and `document_id`, including a unique
  key on `(document_id, id)`;
- `public.document_chunks` with `id`, `document_version_id`, `source_location`,
  `content_sha256`, `embedding_model`, and `embedding_dimension`.

The repository currently contains only the Phase 02 profiles migration. The
document-schema prerequisite is therefore not locally verifiable and the
Phase 08 migration must remain unapplied until that schema is reviewed.

## Ownership and evidence rules

- Conversation ownership is derived from `owner_id = auth.uid()`.
- Message triggers derive `owner_id` from the parent conversation rather than
  trusting a client-provided owner value.
- Conversation document rows require an owned, non-deleted, ready document and
  a version belonging to that same document.
- Existing conversation scope rows preserve their pinned version.
- Citation triggers resolve canonical chunk/version metadata from PostgreSQL.
- Citation source locations are overwritten with the canonical chunk location.
- ChromaDB is not used by these tables and is never an authorization source.
- Assistant messages, claims, citations, and mappings are intended to be
  written by the trusted backend service role after ownership validation.

## RLS summary

Students can read and manage their own conversations and conversation scope.
They can insert only completed user-role messages in their own conversations;
the message trigger clears grounding, model, verification, and latency fields
from student inserts. Claims,
citations, and claim mappings are readable through the owning conversation but
have no student write policies. Trusted backend operations bypass RLS through
the service role and must still perform explicit ownership checks.

## Rollback considerations

No rollback was executed. If the migration has never received data, a reviewed
rollback may remove objects in dependency order:

1. `message_claim_citations`
2. `message_citations`
3. `message_claims`
4. `messages`
5. `conversation_documents`
6. `conversations`
7. Phase 08 trigger functions and indexes

Do not run a destructive rollback after production data exists without a
separate backup, retention, and project-owner approval. Existing migrations
must not be edited or reversed in place.

## Validation status

The migration is local and unapplied. Static structure tests can validate table,
policy, trigger, and constraint declarations, but only a disposable database
with the canonical document schema can validate PostgreSQL execution and RLS
behavior. `supabase db reset`, `supabase db push`, and remote application are
outside this stage.
