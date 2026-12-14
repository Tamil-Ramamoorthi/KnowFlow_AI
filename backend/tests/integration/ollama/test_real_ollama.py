import os

import pytest

from app.config.settings import get_settings
from app.embeddings.service import EmbeddingService


@pytest.mark.ollama
def test_real_ollama_embedding_model_when_enabled():
    if os.getenv("RUN_OLLAMA_INTEGRATION") != "1":
        pytest.skip("Set RUN_OLLAMA_INTEGRATION=1 to run the local Ollama integration test")
    service = EmbeddingService(get_settings())
    if not service.health_check():
        pytest.skip("Configured Ollama embedding model is not available")
    vectors = service.embed_texts(["KnowFlow evidence test"])
    assert len(vectors) == 1
    assert len(vectors[0]) == get_settings().embedding_dimension

