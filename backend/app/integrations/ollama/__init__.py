"""Ollama HTTP adapters."""

__all__ = ["OllamaEmbeddingClient", "OllamaGenerationClient"]


def __getattr__(name: str):
    if name == "OllamaEmbeddingClient":
        from app.integrations.ollama.embeddings import OllamaEmbeddingClient

        return OllamaEmbeddingClient
    if name == "OllamaGenerationClient":
        from app.integrations.ollama.generation import OllamaGenerationClient

        return OllamaGenerationClient
    raise AttributeError(name)
