import asyncio
from typing import Any

import httpx
import jwt

from app.auth.models import CurrentUser
from app.config.settings import Settings


class TokenValidationError(ValueError):
    """Raised when a Supabase access token is not valid for this API."""


class SupabaseJWTVerifier:
    def __init__(self, settings: Settings, client: httpx.AsyncClient | None = None) -> None:
        self.settings = settings
        self._client = client
        self._keys: dict[str, Any] = {}
        self._lock = asyncio.Lock()

    async def verify(self, token: str) -> CurrentUser:
        if not token or not self.settings.supabase_jwks_url:
            raise TokenValidationError("JWT verification is not configured")
        try:
            header = jwt.get_unverified_header(token)
            kid = header.get("kid")
            algorithm = header.get("alg")
            if not kid or algorithm not in {"RS256", "ES256"}:
                raise TokenValidationError("Unsupported token signing configuration")
            key = self._keys.get(kid)
            if key is None:
                await self._refresh_keys(force=True)
                key = self._keys.get(kid)
            if key is None:
                raise TokenValidationError("Signing key was not found")
            claims = jwt.decode(
                token,
                key=key,
                algorithms=[algorithm],
                audience=self.settings.supabase_jwt_audience,
                issuer=self.settings.supabase_jwt_issuer,
                options={"require": ["sub", "aud", "iss", "exp"]},
            )
        except TokenValidationError:
            raise
        except (jwt.InvalidTokenError, httpx.HTTPError, ValueError) as exc:
            raise TokenValidationError("Invalid access token") from exc

        subject = claims.get("sub")
        if not isinstance(subject, str) or not subject:
            raise TokenValidationError("Token subject is missing")
        email = claims.get("email")
        return CurrentUser(
            id=subject,
            email=email if isinstance(email, str) else None,
            email_verified=bool(claims.get("email_confirmed_at") or claims.get("email_verified")),
            claims=claims,
            access_token=token,
        )

    async def _refresh_keys(self, force: bool = False) -> None:
        async with self._lock:
            if self._keys and not force:
                return
            if self._client is not None:
                response = await self._client.get(self.settings.supabase_jwks_url)
            else:
                async with httpx.AsyncClient(timeout=self.settings.request_timeout_seconds) as client:
                    response = await client.get(self.settings.supabase_jwks_url)
            response.raise_for_status()
            payload = response.json()
            keys = payload.get("keys", [])
            self._keys = {str(item["kid"]): jwt.PyJWK.from_dict(item).key for item in keys if item.get("kid")}
