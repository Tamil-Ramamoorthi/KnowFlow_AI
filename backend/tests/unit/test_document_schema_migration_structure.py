from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
MIGRATION = ROOT / "supabase" / "migrations" / "2026121300015_canonical_document_schema.sql"
PHASE08 = ROOT / "supabase" / "migrations" / "202612130002_phase08_conversations.sql"
PHASE02 = ROOT / "supabase" / "migrations" / "202612130001_phase02_profiles.sql"


def _sql() -> str:
    return MIGRATION.read_text(encoding="utf-8").lower()


def test_canonical_document_tables_and_phase_order_are_defined() -> None:
    sql = _sql()
    assert "create table public.documents" in sql
    assert "create table public.document_versions" in sql
    assert "create table public.document_chunks" in sql
    assert "create table public.document_processing_jobs" in sql
    assert "references public.profiles(id) on delete cascade" in sql
    assert "references public.documents(id) on delete cascade" in sql
    assert "references public.document_versions(id) on delete cascade" in sql

    migration_names = sorted(path.name for path in (ROOT / "supabase" / "migrations").glob("*.sql"))
    assert migration_names.index(MIGRATION.name) < migration_names.index(PHASE08.name)


def test_document_integrity_constraints_match_phase08_contract() -> None:
    sql = _sql()
    for expected in (
        "unique (document_id, version_number)",
        "unique (document_id, content_sha256)",
        "unique (document_id, id)",
        "unique (document_version_id, chunk_index)",
        "unique (chroma_collection, chroma_id)",
        "chroma_id = 'chunk:' || id::text",
        "foreign key (current_version_id)",
        "references public.document_versions(id)",
        "source_location jsonb not null",
        "content_sha256 text not null",
        "embedding_model text not null",
        "embedding_dimension integer not null",
        "index_status text not null",
    ):
        assert expected in sql


def test_document_version_page_count_is_format_aware() -> None:
    sql = _sql()
    assert "page_count integer," in sql
    assert "source_format = 'docx' and page_count is null" in sql
    assert "source_format in ('pdf', 'pptx') and page_count > 0 and page_count <= 200" in sql


def test_document_student_updates_are_limited_to_presentation_fields() -> None:
    sql = _sql()
    assert "grant update (title) on table public.documents to authenticated" in sql
    assert "grant insert (owner_id, title, original_filename, mime_type) on table public.documents to authenticated" in sql
    assert "grant select, insert, update on table public.documents to authenticated" not in sql
    assert "with check (owner_id = (select auth.uid()) and deleted_at is null)" in sql
    assert "grant all on table public.documents, public.document_versions" in sql


def test_rls_and_authorization_boundaries_are_explicit() -> None:
    sql = _sql()
    for table in (
        "documents",
        "document_versions",
        "document_chunks",
        "document_processing_jobs",
    ):
        assert f"alter table public.{table} enable row level security" in sql
    assert sql.count("auth.uid()") >= 7
    assert "documents_select_own" in sql
    assert "document_versions_select_own" in sql
    assert "document_chunks_select_own" in sql
    assert "document_processing_jobs_select_own" in sql
    assert "d.status = 'ready'" in sql
    assert "d.deleted_at is null" in sql
    assert "no student insert/update/delete policies" in sql


def test_phase08_dependencies_are_present_without_editing_phase08_migration() -> None:
    phase08_sql = PHASE08.read_text(encoding="utf-8").lower()
    assert "references public.document_versions(document_id, id)" in phase08_sql
    assert "public.document_chunks(id)" in phase08_sql
    assert "source_location" in phase08_sql
    assert "content_sha256" in phase08_sql
    assert "embedding_model" in phase08_sql
    assert "embedding_dimension" in phase08_sql


def test_phase02_public_privileges_are_revoked_and_profile_trigger_is_restricted() -> None:
    sql = PHASE02.read_text(encoding="utf-8").lower()
    assert "security definer" in sql
    assert "set search_path = pg_catalog" in sql
    assert "revoke all on table public.profiles from public, anon" in sql
    assert "grant all on table public.profiles to service_role" in sql
