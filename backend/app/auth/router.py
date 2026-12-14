from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.auth.dependencies import get_current_user
from app.auth.models import CurrentUser
from app.config.settings import get_settings

router = APIRouter(prefix="/auth", tags=["Authentication"])


class CurrentUserResponse(BaseModel):
    user_id: str
    email: str | None
    email_verified: bool


class SessionValidationResponse(BaseModel):
    valid: bool
    expires_at: datetime | None


class CapabilitiesResponse(BaseModel):
    features: dict[str, bool]
    limits: dict[str, int]
    model_status: dict[str, str]


@router.get("/me", response_model=CurrentUserResponse)
async def auth_me(user: Annotated[CurrentUser, Depends(get_current_user)]) -> CurrentUserResponse:
    return CurrentUserResponse(user_id=user.id, email=user.email, email_verified=user.email_verified)


@router.post("/session/validate", response_model=SessionValidationResponse)
async def validate_session(user: Annotated[CurrentUser, Depends(get_current_user)]) -> SessionValidationResponse:
    expiration = user.claims.get("exp")
    expires_at = datetime.fromtimestamp(expiration, tz=timezone.utc) if isinstance(expiration, int | float) else None
    return SessionValidationResponse(valid=True, expires_at=expires_at)


@router.get("/capabilities", response_model=CapabilitiesResponse)
async def capabilities(user: Annotated[CurrentUser, Depends(get_current_user)]) -> CapabilitiesResponse:
    settings = get_settings()
    return CapabilitiesResponse(
        features={"google_oauth": True, "email_password": True, "profile_management": True, "document_upload": False, "rag_chat": False},
        limits={"document_max_bytes": 25 * 1024 * 1024, "document_max_pages": 200},
        model_status={"authentication": "ready", "ollama": "deferred_to_phase_03" if settings.environment != "test" else "not_required"},
    )

