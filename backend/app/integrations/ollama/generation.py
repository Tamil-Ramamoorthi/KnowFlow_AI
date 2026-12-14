from __future__ import annotations

from dataclasses import dataclass
import logging
from typing import Any

import httpx

from app.config.settings import Settings
from app.generation.errors import GenerationError


logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class GenerationTransportResult:
    content: str
    model: str
    prompt_eval_count: int | None = None
    eval_count: int | None = None


class OllamaGenerationClient:
    """HTTP adapter for non-streaming structured Ollama chat generation."""

    def __init__(self, settings: Settings, client: httpx.Client | None = None) -> None:
        self.settings = settings
        self.client = client

    def generate(
        self,
        messages: list[dict[str, str]],
        *,
        model: str | None = None,
        temperature: float | None = None,
        max_output_tokens: int | None = None,
    ) -> GenerationTransportResult:
        if not messages or any(not isinstance(item.get("content"), str) or not item["content"].strip() for item in messages):
            raise GenerationError("GENERATION_INPUT_INVALID", "Generation messages must contain non-empty text")
        payload: dict[str, Any] = {
            "model": model or self.settings.llm_model,
            "messages": messages,
            "stream": False,
            "format": "json",
            "options": {
                "temperature": self.settings.llm_temperature if temperature is None else temperature,
                "num_predict": self.settings.llm_max_output_tokens if max_output_tokens is None else max_output_tokens,
            },
        }
        try:
            response = self._post(payload)
        except httpx.TimeoutException as exc:
            logger.error("ollama_generation_timeout")
            raise GenerationError("LLM_TIMEOUT", "The language model timed out", retryable=True) from exc
        except httpx.ConnectError as exc:
            logger.error("ollama_generation_connection_failed")
            raise GenerationError("LLM_UNAVAILABLE", "The language model is unavailable", retryable=True) from exc
        except httpx.HTTPError as exc:
            logger.error("ollama_generation_http_error")
            raise GenerationError("LLM_HTTP_ERROR", "The language model request failed", retryable=True) from exc

        if response.status_code == 404:
            raise GenerationError("LLM_MODEL_UNAVAILABLE", "The configured language model is unavailable")
        if response.status_code >= 500 or response.status_code in {408, 429}:
            logger.error("ollama_generation_server_error", extra={"status_code": response.status_code})
            raise GenerationError("LLM_TEMPORARY_FAILURE", "The language model failed temporarily", retryable=True)
        if response.status_code >= 400:
            logger.error("ollama_generation_request_rejected", extra={"status_code": response.status_code})
            raise GenerationError("LLM_REQUEST_REJECTED", "The language model rejected the request")
        return self._parse_response(response)

    def model_available(self, model: str | None = None) -> bool:
        try:
            response = self._get("/api/tags")
            if response.status_code != 200:
                return False
            payload = response.json()
            models = payload.get("models", []) if isinstance(payload, dict) else []
            names = {str(model.get("name", "")) for model in models if isinstance(model, dict)}
            return (model or self.settings.llm_model) in names
        except (httpx.HTTPError, ValueError, TypeError):
            return False

    def _post(self, payload: dict[str, Any]) -> httpx.Response:
        url = f"{self.settings.ollama_base_url.rstrip('/')}/api/chat"
        if self.client is not None:
            return self.client.post(url, json=payload, timeout=self.settings.llm_timeout_seconds)
        with httpx.Client(timeout=self.settings.llm_timeout_seconds) as client:
            return client.post(url, json=payload)

    def _get(self, path: str) -> httpx.Response:
        url = f"{self.settings.ollama_base_url.rstrip('/')}{path}"
        if self.client is not None:
            return self.client.get(url, timeout=self.settings.llm_timeout_seconds)
        with httpx.Client(timeout=self.settings.llm_timeout_seconds) as client:
            return client.get(url)

    @staticmethod
    def _parse_response(response: httpx.Response) -> GenerationTransportResult:
        try:
            payload: Any = response.json()
        except ValueError as exc:
            raise GenerationError("LLM_RESPONSE_INVALID", "The language model returned invalid JSON") from exc
        if not isinstance(payload, dict):
            raise GenerationError("LLM_RESPONSE_INVALID", "The language model returned an invalid response")
        message = payload.get("message")
        content = message.get("content") if isinstance(message, dict) else None
        if not isinstance(content, str) or not content.strip():
            raise GenerationError("LLM_RESPONSE_INVALID", "The language model returned no answer content")
        model = payload.get("model")
        return GenerationTransportResult(
            content=content,
            model=str(model) if isinstance(model, str) and model else "unknown",
            prompt_eval_count=OllamaGenerationClient._optional_int(payload.get("prompt_eval_count")),
            eval_count=OllamaGenerationClient._optional_int(payload.get("eval_count")),
        )

    @staticmethod
    def _optional_int(value: object) -> int | None:
        return int(value) if isinstance(value, int) and not isinstance(value, bool) and value >= 0 else None
