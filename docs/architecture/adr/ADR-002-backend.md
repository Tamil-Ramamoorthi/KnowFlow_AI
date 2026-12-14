# ADR-002: FastAPI and Pydantic Backend

## Context

The backend combines authenticated APIs, document parsing, model calls, retrieval, streaming, and background processing.

## Decision

Use Python with FastAPI and Pydantic. Keep HTTP routing, application services, repositories, integrations, and workers separate.

## Alternatives

- Node.js backend: strong web ecosystem but less direct fit for the Python document/AI libraries.
- Django: more framework than required for a modular API-first system.
- Flask: possible, but would require assembling more infrastructure for typed contracts and async APIs.

## Advantages

- Strong Python ecosystem for PyMuPDF and AI adapters.
- OpenAPI generation from typed request/response models.
- Async support for streaming and external I/O.
- Clear dependency injection and testability.

## Disadvantages

- Python concurrency must be handled carefully for CPU-heavy extraction.
- Large model calls still require explicit queueing and timeouts.

## Consequences

CPU-heavy document work runs in the worker, not inside request handlers. Pydantic schemas are the boundary for model output and API contracts.

