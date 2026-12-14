from pydantic import ValidationError
import pytest

from app.schemas.profiles import ProfileUpdateRequest


def test_profile_update_trims_text_and_rejects_privileged_fields():
    request = ProfileUpdateRequest(full_name="  Asha Kumar  ", university="  North University ")
    assert request.full_name == "Asha Kumar"
    assert request.university == "North University"
    with pytest.raises(ValidationError):
        ProfileUpdateRequest(id="another-user")  # type: ignore[call-arg]


def test_profile_image_requires_https():
    with pytest.raises(ValidationError):
        ProfileUpdateRequest(profile_image_url="http://example.com/image.png")

