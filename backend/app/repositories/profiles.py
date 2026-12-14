from dataclasses import dataclass
from datetime import datetime
from typing import Any

import httpx

from app.auth.models import CurrentUser
from app.config.settings import Settings


class ProfileRepositoryError(RuntimeError):
    def __init__(self, code: str, message: str, status_code: int = 503) -> None:
        super().__init__(message)
        self.code = code
        self.status_code = status_code


@dataclass(frozen=True)
class ProfileRecord:
    id: str
    display_name: str
    avatar_url: str | None
    timezone: str
    university: str | None
    degree: str | None
    department: str | None
    academic_year: str | None
    primary_study_goal: str | None
    created_at: datetime
    updated_at: datetime


class SupabaseProfileRepository:
    def __init__(self, settings: Settings, client: httpx.AsyncClient | None = None) -> None:
        self.settings = settings
        self.client = client

    async def get_or_create(self, user: CurrentUser) -> ProfileRecord:
        rows = await self._request("GET", f"/profiles?select=*&id=eq.{user.id}&limit=1", user)
        if rows:
            return self._record(rows[0])
        payload = {"id": user.id, "display_name": user.display_name or (user.email or "Student").split("@")[0]}
        rows = await self._request("POST", "/profiles", user, json=payload, extra_headers={"Prefer": "return=representation"})
        if not rows:
            raise ProfileRepositoryError("PROFILE_NOT_FOUND", "Profile could not be created", 503)
        return self._record(rows[0])

    async def update(self, user: CurrentUser, fields: dict[str, Any]) -> ProfileRecord:
        rows = await self._request("PATCH", f"/profiles?id=eq.{user.id}", user, json=fields, extra_headers={"Prefer": "return=representation"})
        if not rows:
            raise ProfileRepositoryError("PROFILE_NOT_FOUND", "Profile could not be updated", 404)
        return self._record(rows[0])

    async def _request(self, method: str, path: str, user: CurrentUser, json: dict[str, Any] | None = None, extra_headers: dict[str, str] | None = None) -> list[dict[str, Any]]:
        if not self.settings.supabase_url or not self.settings.supabase_anon_key:
            raise ProfileRepositoryError("SUPABASE_NOT_CONFIGURED", "Supabase is not configured", 503)
        headers = {"apikey": self.settings.supabase_anon_key, "Authorization": f"Bearer {user.access_token}"}
        headers.update(extra_headers or {})
        url = f"{self.settings.supabase_url.rstrip('/')}/rest/v1{path}"
        try:
            if self.client is not None:
                response = await self.client.request(method, url, headers=headers, json=json)
            else:
                async with httpx.AsyncClient(timeout=self.settings.request_timeout_seconds) as client:
                    response = await client.request(method, url, headers=headers, json=json)
        except httpx.HTTPError as exc:
            raise ProfileRepositoryError("SUPABASE_PROFILE_UNAVAILABLE", "Profile service unavailable", 503) from exc
        if response.status_code >= 400:
            if response.status_code == 404:
                return []
            raise ProfileRepositoryError("SUPABASE_PROFILE_ERROR", "Profile service unavailable", 503)
        data = response.json()
        return data if isinstance(data, list) else [data]

    @staticmethod
    def _record(row: dict[str, Any]) -> ProfileRecord:
        return ProfileRecord(
            id=str(row["id"]),
            display_name=str(row.get("display_name") or "Student"),
            avatar_url=row.get("avatar_url"),
            timezone=str(row.get("timezone") or "UTC"),
            university=row.get("university"), degree=row.get("degree"), department=row.get("department"),
            academic_year=row.get("academic_year"), primary_study_goal=row.get("primary_study_goal"),
            created_at=datetime.fromisoformat(str(row["created_at"]).replace("Z", "+00:00")),
            updated_at=datetime.fromisoformat(str(row["updated_at"]).replace("Z", "+00:00")),
        )
