from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class CurrentUser:
    id: str
    email: str | None
    email_verified: bool
    claims: dict[str, Any]
    access_token: str = ""

    @property
    def display_name(self) -> str:
        metadata = self.claims.get("user_metadata") or {}
        return str(metadata.get("full_name") or metadata.get("name") or "")
