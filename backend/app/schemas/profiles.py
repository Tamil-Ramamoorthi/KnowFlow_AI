from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator


class ProfileUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    full_name: str | None = Field(default=None, min_length=1, max_length=120)
    university: str | None = Field(default=None, max_length=160)
    degree: str | None = Field(default=None, max_length=120)
    department: str | None = Field(default=None, max_length=120)
    academic_year: str | None = Field(default=None, max_length=40)
    primary_study_goal: str | None = Field(default=None, max_length=500)
    profile_image_url: HttpUrl | None = None
    timezone: str | None = Field(default=None, max_length=80)

    @field_validator("full_name", "university", "degree", "department", "academic_year", "primary_study_goal", mode="before")
    @classmethod
    def normalize_text(cls, value: object) -> object:
        if isinstance(value, str):
            normalized = value.strip()
            return normalized or None
        return value

    @field_validator("profile_image_url")
    @classmethod
    def require_https_image_url(cls, value: HttpUrl | None) -> HttpUrl | None:
        if value is not None and value.scheme != "https":
            raise ValueError("Profile image URL must use HTTPS")
        return value


class ProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    full_name: str
    email: str
    university: str | None
    degree: str | None
    department: str | None
    academic_year: str | None
    primary_study_goal: str | None
    profile_image_url: str | None
    timezone: str
    created_at: datetime
    updated_at: datetime
