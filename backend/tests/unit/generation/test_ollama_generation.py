from __future__ import annotations

from collections.abc import Callable
import json

import httpx
import pytest

from app.config.settings import Settings
from app.generation.errors import GenerationError
from app.integrations.ollama.generation import OllamaGenerationClient


def settings(**overrides: object) -> Settings:
    values: dict[str, object] = {
        "_env_file": None,
        "LLM_MODEL": "llama3.2:latest",
        "LLM_TIMEOUT_SECONDS": 3,
        "OLLAMA_BASE_URL": "http://ollama.test",
    }
    values.update(overrides)
    return Settings(**values)


def transport_for(handler: Callable[[httpx.Request], httpx.Response | Exception]) -> httpx.MockTransport:
    def dispatch(request: httpx.Request) -> httpx.Response:
        result = handler(request)
        if isinstance(result, Exception):
            raise result
        return result

    return httpx.MockTransport(dispatch)


def test_generation_client_posts_structured_chat_request_and_parses_response() -> None:
    captured: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured.update(json.loads(request.read()))
        return httpx.Response(200, json={"model": "llama3.2:latest", "message": {"role": "assistant", "content": "{\"answer\":\"ok\"}"}})

    active_settings = settings()
    with httpx.Client(transport=transport_for(handler)) as client:
        result = OllamaGenerationClient(active_settings, client=client).generate([{"role": "system", "content": "system"}, {"role": "user", "content": "question"}])

    assert result.content == '{"answer":"ok"}'
    assert captured["model"] == "llama3.2:latest"
    assert captured["stream"] is False
    assert captured["format"] == "json"
    assert captured["options"]["temperature"] == active_settings.llm_temperature  # type: ignore[index]


@pytest.mark.parametrize(
    ("response", "error_code"),
    [
        (httpx.Response(404, json={"error": "missing"}), "LLM_MODEL_UNAVAILABLE"),
        (httpx.Response(200, content=b"not-json"), "LLM_RESPONSE_INVALID"),
        (httpx.Response(200, json={"message": {"role": "assistant", "content": ""}}), "LLM_RESPONSE_INVALID"),
    ],
)
def test_generation_client_rejects_unusable_responses(response: httpx.Response, error_code: str) -> None:
    active_settings = settings()
    with httpx.Client(transport=transport_for(lambda _: response)) as client:
        with pytest.raises(GenerationError) as error:
            OllamaGenerationClient(active_settings, client=client).generate([{"role": "user", "content": "question"}])
    assert error.value.code == error_code


def test_generation_client_maps_timeout_and_connection_failures() -> None:
    active_settings = settings()
    with httpx.Client(transport=transport_for(lambda _: httpx.ReadTimeout("offline"))) as client:
        with pytest.raises(GenerationError) as error:
            OllamaGenerationClient(active_settings, client=client).generate([{"role": "user", "content": "question"}])
    assert error.value.code == "LLM_TIMEOUT"
    assert error.value.retryable is True

