from typing import Annotated

from fastapi import APIRouter, Depends, Request

from app.auth.dependencies import get_current_user
from app.auth.models import CurrentUser
from app.config.settings import get_settings
from app.repositories.profiles import SupabaseProfileRepository
from app.schemas.profiles import ProfileResponse, ProfileUpdateRequest
from app.profiles.service import ProfileService

router = APIRouter(prefix="/profiles", tags=["Student profiles"])


def get_profile_service() -> ProfileService:
    return ProfileService(SupabaseProfileRepository(get_settings()))


@router.get("/me", response_model=ProfileResponse)
async def get_my_profile(
    user: Annotated[CurrentUser, Depends(get_current_user)],
    service: Annotated[ProfileService, Depends(get_profile_service)],
) -> ProfileResponse:
    return await service.get_profile(user)


@router.patch("/me", response_model=ProfileResponse)
async def update_my_profile(
    request: ProfileUpdateRequest,
    user: Annotated[CurrentUser, Depends(get_current_user)],
    service: Annotated[ProfileService, Depends(get_profile_service)],
) -> ProfileResponse:
    return await service.update_profile(user, request)

