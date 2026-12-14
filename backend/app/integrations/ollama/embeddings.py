from __future__ import annotations

from collections.abc import Callable, Sequence
import logging
import math
import time
from typing import Any

import httpx

from app.config.settings import Settings
from app.embeddings.errors import EmbeddingServiceError


logger = logging.getLogger(__name__)


class OllamaEmbeddingClient:
    """Small HTTP adapter for Ollama's batch `/api/embed` endpoint."""

    def __init__(
        self,
        settings: Settings,
        client: httpx.Client | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.settings = settings
        self.client = client
        self.sleep = sleep

    def embed_batch(self, texts: Sequence[str]) -> list[list[float]]:
        if not texts or any(not isinstance(text, str) or not text.strip() for text in texts):
            raise EmbeddingServiceError("EMBEDDING_INPUT_INVALID", "Embedding input must contain non-empty text")

        payload = {"model": self.settings.embedding_model, "input": list(texts)}
        max_attempts = self.settings.embedding_max_retries + 1
        for attempt in range(max_attempts):
            try:
                response = self._post(payload)
            except httpx.TimeoutException as exc:
                if attempt + 1 < max_attempts:
                    self._backoff(attempt)
                    continue
                logger.error("ollama_embedding_timeout", extra={"batch_size": len(texts)})
                raise EmbeddingServiceError("OLLAMA_TIMEOUT", "The embedding service timed out", retryable=True) from exc
            except httpx.ConnectError as exc:
                if attempt + 1 < max_attempts:
                    self._backoff(attempt)
                    continue
                logger.error("ollama_embedding_connection_failed", extra={"batch_size": len(texts)})
                raise EmbeddingServiceError("OLLAMA_UNAVAILABLE", "The embedding service is unavailable", retryable=True) from exc
            except httpx.HTTPError as exc:
                logger.error("ollama_embedding_http_error", extra={"batch_size": len(texts)})
                raise EmbeddingServiceError("OLLAMA_HTTP_ERROR", "The embedding service request failed", retryable=True) from exc

            if response.status_code == 404:
                raise EmbeddingServiceError("OLLAMA_MODEL_UNAVAILABLE", "The configured embedding model is unavailable")
            if response.status_code >= 500 or response.status_code in {408, 429}:
                if attempt + 1 < max_attempts:
                    self._backoff(attempt)
                    continue
                logger.error("ollama_embedding_server_error", extra={"status_code": response.status_code, "batch_size": len(texts)})
                raise EmbeddingServiceError("OLLAMA_TEMPORARY_FAILURE", "The embedding service failed temporarily", retryable=True)
            if response.status_code >= 400:
                logger.error("ollama_embedding_request_rejected", extra={"status_code": response.status_code, "batch_size": len(texts)})
                raise EmbeddingServiceError("OLLAMA_REQUEST_REJECTED", "The embedding service rejected the request")

            return self._parse_embeddings(response)

        raise EmbeddingServiceError("OLLAMA_TEMPORARY_FAILURE", "The embedding service failed temporarily", retryable=True)

    def model_available(self) -> bool:
        try:
            response = self._get("/api/tags")
            if response.status_code != 200:
                return False
            payload = response.json()
            models = payload.get("models", []) if isinstance(payload, dict) else []
            names = {str(model.get("name", "")) for model in models if isinstance(model, dict)}
            return self.settings.embedding_model in names
        except (httpx.HTTPError, ValueError, TypeError):
            return False

    def _post(self, payload: dict[str, object]) -> httpx.Response:
        if self.client is not None:
            return self.client.post(f"{self.settings.ollama_base_url.rstrip('/')}/api/embed", json=payload, timeout=self.settings.ollama_timeout_seconds)
        with httpx.Client(timeout=self.settings.ollama_timeout_seconds) as client:
            return client.post(f"{self.settings.ollama_base_url.rstrip('/')}/api/embed", json=payload)

    def _get(self, path: str) -> httpx.Response:
        if self.client is not None:
            return self.client.get(f"{self.settings.ollama_base_url.rstrip('/')}{path}", timeout=self.settings.ollama_timeout_seconds)
        with httpx.Client(timeout=self.settings.ollama_timeout_seconds) as client:
            return client.get(f"{self.settings.ollama_base_url.rstrip('/')}{path}")

    def _backoff(self, attempt: int) -> None:
        delay = self.settings.embedding_retry_base_seconds * (2**attempt)
        if delay > 0:
            self.sleep(delay)

    def _parse_embeddings(self, response: httpx.Response) -> list[list[float]]:
        try:
            payload: Any = response.json()
        except ValueError as exc:
            raise EmbeddingServiceError("EMBEDDING_RESPONSE_INVALID", "The embedding service returned invalid JSON") from exc
        raw_embeddings = payload.get("embeddings") if isinstance(payload, dict) else None
        if not isinstance(raw_embeddings, list) or not raw_embeddings:
            raise EmbeddingServiceError("EMBEDDING_RESPONSE_INVALID", "The embedding service returned no embeddings")

        validated: list[list[float]] = []
        for raw_vector in raw_embeddings:
            if not isinstance(raw_vector, list) or len(raw_vector) != self.settings.embedding_dimension:
                raise EmbeddingServiceError("EMBEDDING_DIMENSION_MISMATCH", "The embedding dimension does not match configuration")
            vector: list[float] = []
            for value in raw_vector:
                if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)):
                    raise EmbeddingServiceError("EMBEDDING_VALUES_INVALID", "The embedding contains invalid numeric values")
                vector.append(float(value))
            validated.append(vector)
        return validated
