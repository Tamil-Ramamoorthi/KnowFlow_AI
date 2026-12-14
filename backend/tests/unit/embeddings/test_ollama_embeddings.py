from collections.abc import Callable

import httpx
import pytest

from app.config.settings import Settings
from app.embeddings.errors import EmbeddingServiceError
from app.embeddings.service import EmbeddingService
from app.integrations.ollama.embeddings import OllamaEmbeddingClient


def embedding_settings(**overrides: object) -> Settings:
    values: dict[str, object] = {
        "_env_file": None,
        "EMBEDDING_DIMENSION": 3,
        "EMBEDDING_BATCH_SIZE": 2,
        "EMBEDDING_MAX_RETRIES": 0,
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


def test_embedding_service_batches_and_validates_vectors():
    def handler(request: httpx.Request) -> httpx.Response:
        payload = request.read()
        count = len(__import__("json").loads(payload)["input"])
        return httpx.Response(200, json={"embeddings": [[0.1, 0.2, 0.3] for _ in range(count)]})

    settings = embedding_settings()
    with httpx.Client(transport=transport_for(handler)) as client:
        service = EmbeddingService(settings, OllamaEmbeddingClient(settings, client=client))
        vectors = service.embed_texts(["one", "two", "three"])

    assert len(vectors) == 3
    assert vectors[0] == [0.1, 0.2, 0.3]


@pytest.mark.parametrize(
    ("payload", "error_code"),
    [
        ({"embeddings": [[0.1, 0.2]]}, "EMBEDDING_DIMENSION_MISMATCH"),
        ({"embeddings": [[0.1, float("inf"), 0.3]]}, "EMBEDDING_VALUES_INVALID"),
        ({"unexpected": []}, "EMBEDDING_RESPONSE_INVALID"),
    ],
)
def test_invalid_embedding_responses_are_rejected(payload: dict[str, object], error_code: str):
    settings = embedding_settings()
    if error_code == "EMBEDDING_VALUES_INVALID":
        response = httpx.Response(200, content=b'{"embeddings":[[0.1,Infinity,0.3]]}', headers={"content-type": "application/json"})
    else:
        response = httpx.Response(200, json=payload)
    with httpx.Client(transport=transport_for(lambda _: response)) as client:
        embedding_client = OllamaEmbeddingClient(settings, client=client)
        with pytest.raises(EmbeddingServiceError) as error:
            embedding_client.embed_batch(["text"])
    assert error.value.code == error_code


def test_ollama_model_unavailable_is_explicit():
    settings = embedding_settings()
    with httpx.Client(transport=transport_for(lambda _: httpx.Response(404, json={"error": "not found"}))) as client:
        with pytest.raises(EmbeddingServiceError) as error:
            OllamaEmbeddingClient(settings, client=client).embed_batch(["text"])
    assert error.value.code == "OLLAMA_MODEL_UNAVAILABLE"


def test_ollama_connection_failure_is_retryable():
    settings = embedding_settings()
    with httpx.Client(transport=transport_for(lambda _: httpx.ConnectError("offline"))) as client:
        with pytest.raises(EmbeddingServiceError) as error:
            OllamaEmbeddingClient(settings, client=client).embed_batch(["text"])
    assert error.value.code == "OLLAMA_UNAVAILABLE"
    assert error.value.retryable is True
