from __future__ import annotations

import json
import os

import pytest

from app.config.settings import get_settings
from app.integrations.ollama.generation import OllamaGenerationClient


@pytest.mark.ollama
def test_real_ollama_verification_model_when_enabled() -> None:
    if os.getenv("RUN_OLLAMA_VERIFICATION_INTEGRATION") != "1":
        pytest.skip("Set RUN_OLLAMA_VERIFICATION_INTEGRATION=1 to run the local verification test")
    settings = get_settings()
    client = OllamaGenerationClient(settings)
    if not client.model_available(settings.verification_model):
        pytest.skip("Configured verification model is not available")
    result = client.generate(
        [
            {"role": "system", "content": "Return JSON only with a reviews array."},
            {"role": "user", "content": "Return {\"reviews\":[]}."},
        ],
        model=settings.verification_model,
        temperature=settings.verification_temperature,
        max_output_tokens=settings.verification_max_output_tokens,
    )
    payload = json.loads(result.content)
    assert isinstance(payload, dict)
    assert isinstance(payload.get("reviews"), list)

