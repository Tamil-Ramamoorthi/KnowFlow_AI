from __future__ import annotations

from typing import Any
from uuid import UUID

import httpx

from app.auth.models import CurrentUser
from app.config.settings import Settings
from app.schemas.retrieval import CanonicalChunkRecord, CanonicalValidationResult


class DocumentValidationRepositoryError(RuntimeError):
    def __init__(self, code: str, message: str, *, retryable: bool = True) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.retryable = retryable


class SupabaseDocumentValidationRepository:
    """Authorizes vector candidates against canonical Supabase rows.

    Chroma IDs and metadata are input only. The returned text and source location
    always come from PostgreSQL after owner, document, version, and index-status
    predicates have been applied.
    """

    def __init__(self, settings: Settings, client: httpx.AsyncClient | None = None) -> None:
        self.settings = settings
        self.client = client

    async def validate_candidates(
        self,
        user: CurrentUser,
        candidate_ids: list[UUID],
        requested_document_ids: list[UUID],
        requested_version_ids: list[UUID],
    ) -> CanonicalValidationResult:
        if not candidate_ids:
            return CanonicalValidationResult()
        try:
            owner_id = UUID(user.id)
        except ValueError as exc:
            raise DocumentValidationRepositoryError("INVALID_AUTHENTICATED_SUBJECT", "Authenticated subject is invalid", retryable=False) from exc
        if not self.settings.supabase_url or not self.settings.supabase_anon_key:
            raise DocumentValidationRepositoryError("SUPABASE_NOT_CONFIGURED", "Supabase is not configured")

        candidates = self._unique(candidate_ids)
        docs_path = (
            "/documents?select=id,owner_id,status,deleted_at,current_version_id"
            f"&id=in.({self._uuid_list(requested_document_ids)})"
            f"&owner_id=eq.{owner_id}&status=eq.ready&deleted_at=is.null"
        )
        documents = await self._request("GET", docs_path, user)
        allowed_documents = {UUID(str(row["id"])) for row in documents}
        if not allowed_documents:
            return CanonicalValidationResult(rejected_chunk_ids=candidates)

        version_rows = await self._request(
            "GET",
            "/document_versions?select=id,document_id"
            f"&document_id=in.({self._uuid_list(list(allowed_documents))})",
            user,
        )
        versions_by_id = {
            UUID(str(row["id"])): UUID(str(row["document_id"]))
            for row in version_rows
            if row.get("id") and row.get("document_id")
        }
        if requested_version_ids:
            requested_versions = set(requested_version_ids)
            versions_by_id = {key: value for key, value in versions_by_id.items() if key in requested_versions}
        if not versions_by_id:
            return CanonicalValidationResult(rejected_chunk_ids=candidates)

        chunk_rows = await self._request(
            "GET",
            "/document_chunks?select=id,document_version_id,chunk_index,content,content_sha256,source_location,embedding_model,embedding_dimension"
            f"&id=in.({self._uuid_list(candidates)})"
            f"&document_version_id=in.({self._uuid_list(list(versions_by_id))})"
            "&index_status=eq.indexed",
            user,
        )
        valid: list[CanonicalChunkRecord] = []
        valid_ids: set[UUID] = set()
        for row in chunk_rows:
            try:
                chunk_id = UUID(str(row["id"]))
                version_id = UUID(str(row["document_version_id"]))
                document_id = versions_by_id[version_id]
                record = CanonicalChunkRecord(
                    chunk_id=chunk_id,
                    document_id=document_id,
                    document_version_id=version_id,
                    chunk_index=int(row["chunk_index"]),
                    text=str(row["content"]),
                    content_sha256=str(row["content_sha256"]),
                    source_location=row["source_location"],
                    embedding_model=str(row["embedding_model"]),
                    embedding_dimension=int(row["embedding_dimension"]),
                )
            except (KeyError, TypeError, ValueError) as exc:
                raise DocumentValidationRepositoryError("CANONICAL_CHUNK_INVALID", "Canonical chunk data is invalid", retryable=False) from exc
            if chunk_id in candidates and document_id in allowed_documents:
                valid.append(record)
                valid_ids.add(chunk_id)
        rejected = [chunk_id for chunk_id in candidates if chunk_id not in valid_ids]
        return CanonicalValidationResult(chunks=valid, rejected_chunk_ids=rejected)

    async def _request(self, method: str, path: str, user: CurrentUser) -> list[dict[str, Any]]:
        headers = {
            "apikey": self.settings.supabase_anon_key,
            "Authorization": f"Bearer {user.access_token}",
        }
        url = f"{self.settings.supabase_url.rstrip('/')}/rest/v1{path}"
        try:
            if self.client is not None:
                response = await self.client.request(method, url, headers=headers)
            else:
                async with httpx.AsyncClient(timeout=self.settings.request_timeout_seconds) as client:
                    response = await client.request(method, url, headers=headers)
        except httpx.HTTPError as exc:
            raise DocumentValidationRepositoryError("SUPABASE_DOCUMENT_UNAVAILABLE", "Document validation service unavailable") from exc
        if response.status_code >= 400:
            raise DocumentValidationRepositoryError("SUPABASE_DOCUMENT_ERROR", "Document validation service unavailable")
        payload = response.json()
        if not isinstance(payload, list):
            raise DocumentValidationRepositoryError("SUPABASE_INVALID_RESPONSE", "Document validation returned an invalid response", retryable=False)
        return payload

    @staticmethod
    def _unique(values: list[UUID]) -> list[UUID]:
        return list(dict.fromkeys(values))

    @staticmethod
    def _uuid_list(values: list[UUID]) -> str:
        return ",".join(str(value) for value in values)

