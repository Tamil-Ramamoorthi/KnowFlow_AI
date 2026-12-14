from app.auth.models import CurrentUser
from app.repositories.profiles import ProfileRecord, SupabaseProfileRepository
from app.schemas.profiles import ProfileResponse, ProfileUpdateRequest


class ProfileService:
    def __init__(self, repository: SupabaseProfileRepository) -> None:
        self.repository = repository

    async def get_profile(self, user: CurrentUser) -> ProfileResponse:
        return self._response(await self.repository.get_or_create(user), user)

    async def update_profile(self, user: CurrentUser, request: ProfileUpdateRequest) -> ProfileResponse:
        payload = request.model_dump(exclude_unset=True)
        mapping = {
            "full_name": "display_name",
            "profile_image_url": "avatar_url",
            "academic_year": "academic_year",
            "primary_study_goal": "primary_study_goal",
        }
        fields = {mapping.get(key, key): (str(value) if key == "profile_image_url" and value is not None else value) for key, value in payload.items()}
        if not fields:
            return await self.get_profile(user)
        return self._response(await self.repository.update(user, fields), user)

    @staticmethod
    def _response(record: ProfileRecord, user: CurrentUser) -> ProfileResponse:
        return ProfileResponse(
            id=record.id,
            full_name=record.display_name,
            email=user.email or "",
            university=record.university,
            degree=record.degree,
            department=record.department,
            academic_year=record.academic_year,
            primary_study_goal=record.primary_study_goal,
            profile_image_url=record.avatar_url,
            timezone=record.timezone,
            created_at=record.created_at,
            updated_at=record.updated_at,
        )

