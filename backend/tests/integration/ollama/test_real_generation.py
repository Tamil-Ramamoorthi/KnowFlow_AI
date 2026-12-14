from __future__ import annotations

import os
import json

import pytest

from app.config.settings import get_settings
from app.integrations.ollama.generation import OllamaGenerationClient


@pytest.mark.ollama
def test_real_ollama_generation_model_when_enabled() -> None:
    if os.getenv("RUN_OLLAMA_GENERATION_INTEGRATION") != "1":
        pytest.skip("Set RUN_OLLAMA_GENERATION_INTEGRATION=1 to run the local Ollama generation test")
    settings = get_settings()
    client = OllamaGenerationClient(settings)
    if not client.model_available():
        pytest.skip("Configured LLM model is not available")
    result = client.generate([
        {"role": "system", "content": "Return JSON only with an answer field."},
        {"role": "user", "content": "Return {\"answer\":\"ok\"}."},
    ])
    payload = json.loads(result.content)
    assert isinstance(payload, dict)
    assert isinstance(payload.get("answer"), str)
