# ADR-009: PostgreSQL-Backed Processing Queue

## Context

Document extraction, embedding, and indexing are too slow and resource-intensive for synchronous HTTP requests. The initial system should avoid unnecessary infrastructure.

## Decision

Use `document_processing_jobs` as a PostgreSQL-backed queue. Workers claim jobs with row locking and `SKIP LOCKED`, receive a lease, heartbeat while processing, and update status atomically. Deterministic idempotency keys prevent duplicate work; expired leases are recovered by a reaper; exhausted or permanent failures enter `dead_letter`.

## Alternatives

- Redis/Celery: powerful, but adds services, deployment work, and operational overhead.
- FastAPI background tasks: not durable across process restarts and unsuitable for long jobs.
- Cloud task service: adds provider dependency before scale requires it.

## Advantages

- Uses an already required durable system.
- Supports retries, locking, and audit state.
- Minimal initial infrastructure.

## Disadvantages

- Not ideal for high-volume distributed workloads.
- Requires careful lock, timeout, and retry design.

## Consequences

The worker must be independently runnable. Queue capacity, stale leases, heartbeats, retries, dead-letter records, reconciliation, and idempotency require tests and monitoring. A dedicated queue may be introduced later without changing the domain job model.
