# KnowFlow AI System Overview

## Status

Phase 01 architecture baseline. Documentation only; implementation has not started.

## Product identity

KnowFlow AI is an evidence-based, RAG-powered intelligent learning assistant.

Tagline: **Upload. Understand. Visualize. Master.**

The primary product outcome is a personalized learning path generated from a student's private academic documents. Answers must be traceable to source documents and pages, and the system must abstain when adequate evidence is unavailable.

## Approved technology stack

| Area | Decision | Reason |
|---|---|---|
| Frontend | React, TypeScript, Vite, Tailwind CSS | Component-based UI, type safety, fast local development, and a small deployment footprint. |
| Backend | Python, FastAPI, Pydantic | Strong fit for document/AI workloads, typed request contracts, async APIs, and simple deployment. |
| Authentication | Supabase Auth with Google OAuth | Managed OAuth/session lifecycle and direct integration with Supabase identity and RLS. |
| Database | Supabase PostgreSQL | Relational ownership, transactional state, full-text retrieval, analytics, and managed operations. |
| Storage | Supabase private Storage | Private object storage, signed URLs, and storage policies aligned with Supabase identities. |
| Vector database | ChromaDB | Lightweight local-first vector persistence compatible with the approved Ollama embedding workflow. |
| Embeddings | `nomic-embed-text` through Ollama | Local/private embedding runtime with a stable embedding-only model contract. |
| Primary LLM | `llama3.2` through Ollama | Local/private generation with acceptable resource requirements for an initial system. |
| Optional advanced model | `phi4-reasoning` through Ollama | Optional verifier/Think Mode model when hardware supports it; never a required dependency. |
| Document processing | PyMuPDF, python-docx, python-pptx | Direct processing of the three approved document formats without a broad framework dependency. |
| Mind maps | React Flow | Interactive node/edge rendering in the React application. |
| Testing | Pytest, Vitest | Native-fit backend and frontend unit/integration test tooling. |

LangChain, LangGraph, Redis, and Celery are intentionally deferred. The first implementation uses typed Python services and a PostgreSQL-backed queue.

## Final application limits

These are application-level configuration values, not provider guarantees:

| Setting | Initial value | Configuration key concept |
|---|---:|---|
| Maximum document size | 25 MB | `DOCUMENT_MAX_BYTES` |
| Maximum document pages/slides | 200 | `DOCUMENT_MAX_PAGES` |
| OCR | Optional | `OCR_ENABLED` |
| Image generation | Optional Phase 09 feature | `IMAGE_GENERATION_ENABLED` |
| General AI questions | Deferred separate mode | `GENERAL_AI_MODE_ENABLED` remains false initially |
| Document sharing | Unsupported initially | No sharing flag or public policy in the first release |
| Quiz answer reveal | After submission | `QUIZ_REVEAL_POLICY=after_submission` |
| Database | Supabase free tier initially | Environment-specific Supabase project |

All limits belong in one typed backend settings module and should be exposed to the frontend only through a safe capability/configuration response. No limit may be duplicated as an unexplained literal in an API handler.

## Logical components

```text
React/Vite frontend
        |
        | Supabase session + HTTPS API calls
        v
FastAPI API
  |       |        |         |
  |       |        |         +--> Ollama model runtime
  |       |        +------------> ChromaDB
  |       +---------------------> Supabase Storage
  +-----------------------------> Supabase PostgreSQL

PostgreSQL-backed worker
  +--> document extraction/chunking
  +--> embeddings
  +--> Chroma indexing
  +--> quiz/mind-map generation jobs
```

## Core design principles

1. PostgreSQL is the canonical source for ownership, document metadata, document versions, chunk text, citations, and learning records.
2. ChromaDB is a retrieval index, not an authorization system or source-of-truth database.
3. Every generated answer is built from a bounded evidence context and validated citations.
4. Grounding confidence is distinct from factual correctness.
5. Uploaded content is untrusted data and may contain prompt injection.
6. Think Mode may expose verification summaries but never private chain-of-thought.
7. AI integrations are adapters behind application interfaces so Ollama can be relocated or replaced later.
8. A failed dependency must produce an explicit, recoverable state rather than a fabricated answer.

## Scope boundaries

Included initially:

- Google-authenticated student accounts.
- Private PDF, DOCX, and PPTX ingestion.
- Multi-document chat selection.
- Evidence-grounded answers with page/slide citations.
- Normal Mode and verified Think Mode.
- Quizzes, topic explanations, mind maps, and analytics.

Deferred:

- General-purpose AI questions outside uploaded material.
- Document sharing and collaboration.
- Mandatory OCR.
- Mandatory image generation.
- Multi-tenant organization administration.

