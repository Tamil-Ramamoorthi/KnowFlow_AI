"""Embedding generation and document indexing services."""

__all__ = ["EmbeddingService"]


def __getattr__(name: str):
    if name == "EmbeddingService":
        from app.embeddings.service import EmbeddingService

        return EmbeddingService
    raise AttributeError(name)
