# KnowFlow AI Deployment Architecture

## Deployment posture

The deployment plan has three distinct tiers. Local development is fully defined. The hackathon demonstration has a minimum viable option. Production hosting for ChromaDB and Ollama remains pending until hardware, privacy, traffic, and budget are known.

## A. Local development

```text
Local React/Vite frontend
Local FastAPI API on Windows
Local PostgreSQL-backed worker
Local Ollama
Ubuntu WSL Chroma HTTP server with persistent data volume
Supabase development project for Auth, PostgreSQL, and Storage
```

Required configuration:

```text
API_BASE_URL=http://localhost:<api-port>
OLLAMA_BASE_URL=http://localhost:11434
CHROMA_MODE=remote
CHROMA_SERVER_HOST=localhost
CHROMA_SERVER_PORT=8001
CHROMA_SERVER_SSL=false
CHROMA_COLLECTION_NAME=knowflow_chunks
SUPABASE_URL=<development-project>
SUPABASE_ANON_KEY=<development-public-key>
```

The backend must use `OLLAMA_BASE_URL`; it must not hard-code or assume localhost. If FastAPI runs in Docker, `localhost` refers to the container, not the developer host. Use the platform-specific host gateway or an explicit reachable hostname.

Development health checks:

- Process liveness.
- Supabase database connectivity.
- Supabase Storage connectivity.
- Chroma HTTP collection availability and dimension.
- Ollama connectivity.
- Required model availability: `nomic-embed-text` and `llama3.2`.
- Optional model availability: `phi4-reasoning`.

## B. Hackathon demonstration

### Minimum viable demo: single controlled machine

The lowest-risk demo keeps FastAPI, worker, Ollama, and the WSL-hosted
persistent Chroma server on one controlled Windows machine while using Supabase
for Auth, PostgreSQL, and Storage:

```text
Browser
  -> local or LAN-hosted frontend
  -> FastAPI + worker on demo machine
  -> Ollama on demo machine
  -> Chroma HTTP server in Ubuntu WSL on demo machine
  -> Supabase hosted services
```

This is appropriate for a live presentation, screen recording, or controlled LAN demonstration. It avoids pretending that a hosted backend can reach a developer laptop's `localhost`.

### Shareable/public demo option

If a public URL is required:

```text
Hosted static frontend
Hosted FastAPI + worker
Supabase hosted Auth/PostgreSQL/Storage
Persistent Chroma volume on the backend host or dedicated vector host
Reachable Ollama service on the same private network or a separately secured model host
```

The public demo is viable only when the backend can reach Ollama over a secured network path and Chroma has persistent storage or an automated rebuild path. A static frontend alone is not a complete public demo.

Recommended demo safeguards:

- Use a separate Supabase demo project.
- Seed only non-sensitive academic documents.
- Limit upload size to 25 MB and pages/slides to 200.
- Restrict user signups or publish a controlled demo account if appropriate.
- Add visible dependency-degraded states.
- Monitor Ollama latency, worker queue age, and Chroma readiness.

Free hosting limitations:

- Free web services may sleep or restart.
- Ephemeral disks cannot be treated as durable Chroma storage.
- Free serverless functions are not a suitable home for document parsing, workers, Chroma persistence, and Ollama calls.
- Free database offerings may have expiration, storage, bandwidth, or backup limitations.

For the initial demonstration, use Supabase for durable PostgreSQL/Storage rather than a temporary free database. Provider details can change; see [Render free services](https://render.com/docs/free), [Vercel function limits](https://vercel.com/docs/functions/limitations), and [Supabase pricing](https://supabase.com/pricing).

## C. Future production

The following remain pending, not silently finalized:

- Production ChromaDB host and persistent-volume/SLA strategy.
- Production Ollama host, GPU/CPU capacity, concurrency, and private networking.
- Whether a managed vector service or a PostgreSQL vector extension becomes operationally preferable.
- Queue scaling beyond the PostgreSQL-backed worker.
- Backup, disaster recovery, and retention requirements.

The production design must preserve the current contracts: PostgreSQL remains canonical, Chroma is rebuildable, Ollama is accessed through an adapter, and all health checks are explicit.

## Persistent storage and vector rebuilding

Preferred order:

1. Persistent Chroma directory owned by the WSL Chroma server in local development.
2. Persistent container volume for the demo.
3. Rebuildable Chroma index from canonical PostgreSQL chunks for an ephemeral environment.
4. Re-evaluate managed vector infrastructure only after measuring scale and operational cost.

Rebuild procedure:

1. Verify PostgreSQL chunks and embedding model configuration.
2. Create a new collection for the exact model/dimension.
3. Re-embed or restore vectors from an approved backup.
4. Upsert deterministic IDs and derived metadata.
5. Compare counts and sample retrievals.
6. Switch the active collection configuration.
7. Resume queued retrieval/index jobs.

During rebuild, affected document versions remain unavailable for grounded retrieval rather than silently falling back to unverified generation.

## Worker and model health

Health states:

```text
live         = process responds
ready        = required database and Storage dependencies available
vector_ready = active Chroma collection available and dimension-compatible
ai_ready     = required Ollama models reachable
```

The API uses connection timeouts, model request timeouts, bounded retries, concurrency limits, and a circuit-breaker/degraded state. It returns `503 DEPENDENCY_UNAVAILABLE` when a required capability is unavailable.

## Secret and network separation

- Frontend receives only public Supabase configuration and API URL.
- FastAPI receives server credentials and model endpoints.
- Worker credentials are not exposed to the browser.
- Chroma filesystem is mounted only where the vector service runs; the Windows backend uses HTTP and never mounts the data directory.
- Ollama is reachable only from backend/worker network paths.
- Signed URLs are short-lived and issued after ownership validation.
