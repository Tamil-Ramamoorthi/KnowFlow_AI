# ADR-010: Split Frontend, Backend, Data, and Model Runtime

## Context

The browser application is static, while FastAPI, document processing, Chroma persistence, and Ollama have different runtime requirements.

## Decision

Define three tiers: local development with local Ollama and persistent Chroma; a hackathon demonstration using either one controlled machine or a reachable hosted backend/model/vector path; and future production with ChromaDB and Ollama hosting still pending capacity and privacy decisions. The frontend may be static, FastAPI and the worker may be containerized, and PostgreSQL/Storage remain on Supabase.

## Alternatives

- Deploy everything serverless: unsuitable for local model calls, parsing, workers, and persistent vectors.
- Run everything on a developer laptop: useful for development but not a shareable demo.
- Use a single large VM: operationally simple but less aligned with the approved managed database/storage setup.

## Advantages

- Each component matches its runtime needs.
- Frontend deployment remains inexpensive.
- Model runtime can move without changing API contracts.
- Supabase supplies identity, database, and Storage.

## Disadvantages

- More network boundaries and environment variables.
- Free-tier services may sleep, restart, or lack persistent disk.
- Chroma rebuilds may temporarily degrade retrieval.

## Consequences

Health checks, persistent-storage checks, dependency timeouts, and rebuild procedures are first-class. Deployment documentation must distinguish development-local Ollama from production-hosted Ollama and must never assume `localhost` points to the developer machine. Production model and vector hosting remain explicit approval items.
