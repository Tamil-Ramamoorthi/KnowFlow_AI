from pathlib import Path


MIGRATION = (
    Path(__file__).resolve().parents[3]
    / "supabase"
    / "migrations"
    / "202612130002_phase08_conversations.sql"
)


def migration_text() -> str:
    return MIGRATION.read_text(encoding="utf-8")


def test_phase08_migration_defines_all_conversation_entities() -> None:
    sql = migration_text().lower()
    for table in (
        "conversations",
        "conversation_documents",
        "messages",
        "message_claims",
        "message_citations",
        "message_claim_citations",
    ):
        assert f"create table if not exists public.{table}" in sql


def test_phase08_migration_contains_ownership_rls_and_integrity_guards() -> None:
    sql = migration_text().lower()
    assert sql.count("enable row level security") == 6
    assert "auth.uid()" in sql
    assert "owner_id = (select auth.uid())" in sql
    assert "references public.document_versions(document_id, id)" in sql
    assert "validate_message_citation_source" in sql
    assert "validate_message_claim_citation_link" in sql
    assert "messages_role_check" in sql
    assert "messages_status_check" in sql
    assert "message_citations_unique_label" in sql


def test_phase08_citations_require_ready_live_indexed_canonical_sources() -> None:
    sql = migration_text().lower()
    assert "join public.documents d on d.id = dv.document_id" in sql
    assert "d.status = 'ready'" in sql
    assert "d.deleted_at is null" in sql
    assert "dc.index_status = 'indexed'" in sql
    assert "citation chunk is not a canonical ready, non-deleted, indexed document chunk" in sql
    assert "new.document_id <> canonical_document_id" in sql
    assert "new.document_version_id <> canonical_version_id" in sql


def test_phase08_security_definer_functions_are_schema_restricted_and_public_is_revoked() -> None:
    sql = migration_text().lower()
    assert sql.count("security definer") == 4
    assert sql.count("set search_path = pg_catalog") == 4
    assert "set search_path = pg_catalog, public" not in sql
    assert sql.count("revoke all on function public.") == 4
    assert sql.count("from public, anon") == 6
    assert "to service_role" in sql


def test_phase08_migration_has_atomic_document_schema_prerequisite_guard() -> None:
    sql = migration_text().lower()
    guard = sql.index("do $$")
    first_table = sql.index("create table if not exists public.conversations")
    assert guard < first_table
    for table in ("public.documents", "public.document_versions", "public.document_chunks"):
        assert f"to_regclass('{table}')" in sql
    assert "not partially applied" in sql
