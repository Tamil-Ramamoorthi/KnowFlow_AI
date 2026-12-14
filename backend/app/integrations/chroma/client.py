from __future__ import annotations

from pathlib import Path
from typing import Any

import chromadb

from app.config.settings import Settings


class ChromaClientError(RuntimeError):
    """Safe error raised while constructing or checking a Chroma client."""

    def __init__(self, code: str, message: str, *, retryable: bool = True) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.retryable = retryable


def create_chroma_client(settings: Settings, *, client: Any | None = None) -> Any:
    """Create the configured Chroma client without cross-mode fallback.

    Injected clients are returned unchanged so unit tests and application
    composition roots can provide their own client implementation.
    """
    if client is not None:
        return client

    if settings.chroma_mode == "remote":
        try:
            remote_client = chromadb.HttpClient(
                host=settings.chroma_server_host,
                port=settings.chroma_server_port,
                ssl=settings.chroma_server_ssl,
            )
            remote_client.heartbeat()
            return remote_client
        except Exception as exc:
            raise ChromaClientError(
                "CHROMA_SERVER_UNAVAILABLE",
                "The configured remote Chroma server is unavailable",
                retryable=True,
            ) from exc

    if settings.chroma_mode == "local":
        try:
            return chromadb.PersistentClient(path=Path(settings.chroma_persist_directory))
        except Exception as exc:
            raise ChromaClientError(
                "CHROMA_LOCAL_INITIALIZATION_FAILED",
                "The local Chroma client could not be initialized",
                retryable=True,
            ) from exc

    raise ChromaClientError(
        "CHROMA_INVALID_MODE",
        "CHROMA_MODE must be either 'remote' or 'local'",
        retryable=False,
    )
