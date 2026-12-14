# ADR-006: Ollama Models for Embeddings and Generation

## Context

KnowFlow AI needs a private/local model runtime suitable for development and a hackathon demo, without binding the application to a hosted model API.

## Decision

Use Ollama adapters with `nomic-embed-text` for embeddings and `llama3.2` for generation. Treat `phi4-reasoning` as optional for advanced verification or Think Mode.

## Alternatives

- Hosted LLM API: potentially higher quality but adds cost, privacy concerns, and network dependency.
- Direct model-server implementation: unnecessary operational complexity.
- Multiple mandatory models: increases resource and deployment requirements.

## Advantages

- Local/private development.
- Consistent HTTP adapter boundary.
- Model selection can be configured without changing domain code.

## Disadvantages

- Local CPU/GPU resources limit throughput.
- Model availability is not guaranteed in hosted deployment.
- Output quality requires evaluation and verification.

## Consequences

Health checks, timeouts, model availability checks, concurrency limits, and graceful degraded states are mandatory. Model output is never trusted without schema and evidence validation.

