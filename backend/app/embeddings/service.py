from __future__ import annotations

from collections.abc import Sequence

from app.config.settings import Settings, get_settings
from app.embeddings.errors import EmbeddingServiceError
from app.integrations.ollama.embeddings import OllamaEmbeddingClient
from app.schemas.documents import DocumentChunk
from app.schemas.embeddings import EmbeddingVector


class EmbeddingService:
    """Generates validated vectors for canonical Phase 03 chunks."""

    def __init__(self, settings: Settings | None = None, client: OllamaEmbeddingClient | None = None) -> None:
        active_settings = settings or get_settings()
        self.settings = active_settings
        self.client = client or OllamaEmbeddingClient(active_settings)

    def embed_texts(self, texts: Sequence[str]) -> list[list[float]]:
        if not texts:
            return []
        values: list[list[float]] = []
        batch_size = self.settings.embedding_batch_size
        for start in range(0, len(texts), batch_size):
            batch = list(texts[start : start + batch_size])
            vectors = self.client.embed_batch(batch)
            if len(vectors) != len(batch):
                raise EmbeddingServiceError("EMBEDDING_COUNT_MISMATCH", "The embedding service returned an unexpected vector count")
            values.extend(vectors)
        return values

    def embed_chunks(self, chunks: Sequence[DocumentChunk]) -> list[EmbeddingVector]:
        vectors = self.embed_texts([chunk.text for chunk in chunks])
        return [
            EmbeddingVector(
                chunk_id=chunk.chunk_id,
                values=vector,
                model=self.settings.embedding_model,
                dimension=self.settings.embedding_dimension,
            )
            for chunk, vector in zip(chunks, vectors, strict=True)
        ]

    def health_check(self) -> bool:
        return self.client.model_available()
