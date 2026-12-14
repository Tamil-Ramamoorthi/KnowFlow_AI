# KnowFlow AI Coding Standards

## General principles

- Prefer small, typed, testable modules.
- Keep business rules out of HTTP routers and UI components.
- Make ownership explicit in every service method.
- Do not silently catch errors.
- Do not log secrets, access tokens, prompts, or full document text.
- Use configuration instead of unexplained literals.
- Preserve source evidence and provenance.

## Python

- Use type hints for public functions.
- Use Pydantic models at API and model boundaries.
- Keep repository calls behind repository interfaces or clearly scoped adapters.
- Use structured exceptions with stable error codes.
- Use async only where it provides real I/O benefit.
- Keep model prompts in versioned generation modules, not route handlers.
- Write unit tests for chunking, retrieval, verification, and ownership.

## TypeScript

- Enable strict TypeScript mode.
- Prefer discriminated unions for API states and streaming events.
- Keep API response parsing typed and centralized.
- Keep server state in the query/data layer, not a global UI store.
- Keep feature components within their feature directory unless genuinely reusable.
- Avoid `any`; use `unknown` and validation for external data.

## API and database

- Use UUID strings in API contracts.
- Use ISO-8601 UTC timestamps.
- Use cursor pagination for potentially large lists.
- Use stable error codes.
- Require explicit authorization before repository access.
- Never accept client-provided ownership fields as authority.

## AI-specific rules

- Treat model output as untrusted until parsed and validated.
- Never use embedding similarity as answer confidence.
- Every answer claim must be traceable to evidence or explicitly labeled as an interpretation.
- Never expose private chain-of-thought.
- Keep model names, prompts, token budgets, and thresholds configurable.
- Add regression fixtures whenever a citation or grounding bug is found.

## Testing

- Tests must be deterministic where possible.
- External Ollama and Chroma calls are mocked in unit tests.
- Integration tests use isolated fixtures and data.
- Every authorization bug receives a regression test.
- Evaluation datasets are versioned and labeled.

