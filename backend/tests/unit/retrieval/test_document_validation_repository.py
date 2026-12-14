from __future__ import annotations

import asyncio
from uuid import UUID

import httpx

from app.auth.models import CurrentUser
from app.config.settings import Settings
from app.repositories.documents import SupabaseDocumentValidationRepository


OWNER = UUID("33333333-3333-4333-8333-333333333333")
DOC = UUID("11111111-1111-4111-8111-111111111111")
VERSION = UUID("22222222-2222-4222-8222-222222222222")
CHUNK = UUID("44444444-4444-4444-8444-444444444444")


def current_user() -> CurrentUser:
    return CurrentUser(id=str(OWNER), email="student@example.test", email_verified=True, claims={}, access_token="test-token")


def repository(handler) -> SupabaseDocumentValidationRepository:
    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    settings = Settings(_env_file=None, SUPABASE_URL="https://example.supabase.test", SUPABASE_ANON_KEY="anon")
    return SupabaseDocumentValidationRepository(settings, client)


def test_repository_returns_only_ready_owned_indexed_canonical_chunk() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/documents"):
            return httpx.Response(200, json=[{"id": str(DOC), "owner_id": str(OWNER), "status": "ready", "deleted_at": None}])
        if request.url.path.endswith("/document_versions"):
            return httpx.Response(200, json=[{"id": str(VERSION), "document_id": str(DOC)}])
        if request.url.path.endswith("/document_chunks"):
            return httpx.Response(200, json=[{
                "id": str(CHUNK),
                "document_version_id": str(VERSION),
                "chunk_index": 0,
                "content": "canonical database text",
                "content_sha256": "1" * 64,
                "source_location": {"type": "pdf_page", "page_start": 1, "page_end": 1, "display": "Page 1"},
                "embedding_model": "nomic-embed-text:latest",
                "embedding_dimension": 768,
            }])
        return httpx.Response(404)

    async def run():
        repo = repository(handler)
        try:
            return await repo.validate_candidates(current_user(), [CHUNK], [DOC], [VERSION])
        finally:
            await repo.client.aclose()  # type: ignore[union-attr]

    result = asyncio.run(run())
    assert result.rejected_chunk_ids == []
    assert result.chunks[0].text == "canonical database text"


def test_repository_rejects_candidate_when_owner_scope_has_no_document() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/documents"):
            return httpx.Response(200, json=[])
        raise AssertionError("no version or chunk query is allowed without an owned document")

    async def run():
        repo = repository(handler)
        try:
            return await repo.validate_candidates(current_user(), [CHUNK], [DOC], [VERSION])
        finally:
            await repo.client.aclose()  # type: ignore[union-attr]

    result = asyncio.run(run())
    assert result.chunks == []
    assert result.rejected_chunk_ids == [CHUNK]
