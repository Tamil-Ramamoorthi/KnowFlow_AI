# ADR-005: ChromaDB as Vector Retrieval Index

## Context

The application needs semantic retrieval for private academic documents while keeping the initial system local-first and simple.

## Decision

Use ChromaDB for embeddings and vector retrieval. PostgreSQL remains the canonical store for chunk text, generic source locations, metadata, version scope, and authorization. Chroma metadata filters are derived optimization filters only; every candidate is revalidated in PostgreSQL.

## Alternatives

- PostgreSQL pgvector: fewer moving parts, but not part of the approved baseline and would change the vector architecture.
- Managed vector service: stronger operations but adds cost, credentials, and another hosted dependency.
- In-memory vectors: unsuitable for restart and persistence.

## Advantages

- Local development is simple.
- Supports metadata-filtered retrieval.
- Clear separation between relational source and derived vector index.

## Disadvantages

- Persistence and deployment require explicit disk strategy.
- Synchronization with PostgreSQL must be implemented.
- Free ephemeral hosts can lose the index.

## Consequences

Every record uses `chunk:<postgres_uuid>`. Reconciliation, leases/retries around indexing, and rebuild procedures are mandatory. Chroma cannot make authorization decisions, and loss of Chroma must result in degraded retrieval or rebuild—not unsupported generation.
