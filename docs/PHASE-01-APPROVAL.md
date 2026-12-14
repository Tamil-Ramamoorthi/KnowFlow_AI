# KnowFlow AI Phase 01 Approval Checklist

## Approval status

Status: **Pending project-owner approval**

Phase 02 must not begin until this document is explicitly approved.

## Workspace inspection

- [x] Workspace inspected before documentation changes.
- [x] No existing source files were modified.
- [x] No packages were installed.
- [x] No migrations were created.
- [x] No application source code was created.
- [x] No OAuth or AI integration was configured.

## Product scope

- [ ] Evidence-grounded academic document assistant approved.
- [ ] Personalized learning path is the primary outcome.
- [ ] General AI questions deferred.
- [ ] Document sharing deferred.
- [ ] Image generation optional and deferred to Phase 09.
- [ ] OCR optional.

## Technology decisions

- [ ] React, TypeScript, Vite, Tailwind CSS approved.
- [ ] Python, FastAPI, Pydantic approved.
- [ ] Supabase Auth and Google OAuth approved.
- [ ] Supabase PostgreSQL approved.
- [ ] Supabase private Storage approved.
- [ ] ChromaDB approved as vector index.
- [ ] Ollama approved for local development.
- [ ] `nomic-embed-text` approved for embeddings.
- [ ] `llama3.2` approved as primary LLM.
- [ ] `phi4-reasoning` approved as optional only.
- [ ] PyMuPDF, python-docx, and python-pptx approved.
- [ ] React Flow approved.
- [ ] Pytest and Vitest approved.
- [ ] LangChain and LangGraph deferred.
- [ ] Redis and Celery deferred.
- [ ] PostgreSQL-backed processing queue approved.

## Limits and behavior

- [ ] Initial maximum document size: 25 MB.
- [ ] Initial maximum pages/slides: 200.
- [ ] Limits are centralized and configurable.
- [ ] Scanned PDF OCR is optional.
- [ ] Quiz answers reveal after submission.
- [ ] Unsupported questions may receive an abstention response.
- [ ] No 100% accuracy claim will be made.

## Database and ownership

- [ ] PostgreSQL is canonical for document metadata and chunk text.
- [ ] Chroma stores embeddings and retrieval metadata only.
- [ ] Deterministic Chroma ID is `chunk:<document_chunks.id>`.
- [ ] Document versioning is approved.
- [ ] Conversation document join is approved.
- [ ] Quiz scope and citation joins are approved.
- [ ] RLS policy matrix is approved.
- [ ] Private storage path policy is approved.

## RAG and verification

- [ ] Page-aware semantic chunking approved.
- [ ] Initial chunk target 350–600 tokens approved.
- [ ] Initial overlap 60–80 tokens approved.
- [ ] Dense plus PostgreSQL lexical retrieval approved.
- [ ] RRF fusion approved.
- [ ] Context token budget is configurable.
- [ ] Citation labels are backend-controlled.
- [ ] Claim-level verification is required.
- [ ] Embedding similarity is not treated as answer confidence.
- [ ] Grounding is distinct from factual correctness.
- [ ] Think Mode never exposes private chain-of-thought.

## Security

- [ ] JWT issuer/audience/signature/expiry validation approved.
- [ ] User ownership is enforced by services, repositories, and RLS.
- [ ] Service-role secrets remain server-side.
- [ ] Signed URLs are short-lived.
- [ ] MIME and magic-byte validation is required.
- [ ] Prompt injection protection is required.
- [ ] Rate limits are required.
- [ ] Public errors use stable codes and request IDs.

## Deployment

- [ ] Development uses local React, FastAPI, Ollama, persistent Chroma, and Supabase development project.
- [ ] Production/demo uses hosted frontend, FastAPI backend, Supabase database/storage, persistent or rebuildable Chroma, and separately hosted Ollama.
- [ ] Backend does not assume local Ollama is available after deployment.
- [ ] AI, database, storage, and vector health checks are required.
- [ ] Free-tier sleep, storage, bandwidth, and persistence limitations are accepted.
- [ ] Chroma persistence/rebuild strategy is approved.

## Required documentation review

- [ ] `docs/architecture/system-overview.md`
- [ ] `docs/architecture/data-flow.md`
- [ ] `docs/architecture/rag-pipeline.md`
- [ ] `docs/architecture/database-design.md`
- [ ] `docs/architecture/security.md`
- [ ] `docs/architecture/deployment.md`
- [ ] `docs/architecture/folder-structure.md`
- [ ] `docs/architecture/api-architecture.md`
- [ ] All ten ADRs under `docs/architecture/adr/`
- [ ] `docs/development/implementation-roadmap.md`
- [ ] `docs/development/coding-standards.md`
- [ ] `docs/evaluation/evaluation-strategy.md`

## Refinement verification

The following refinements were reviewed and documented. These are verification results, not project-owner approval.

- [x] `documents.current_version_id` is a nullable, deferred FK to `document_versions` with same-document validation and `ON DELETE SET NULL`.
- [x] PDF page, PPTX slide, and DOCX logical section/paragraph citation locations use a generic validated `source_location` representation.
- [x] DOCX citations do not invent printed page numbers.
- [x] Claim-level evidence is modeled through `message_claims`, `message_citations`, and `message_claim_citations`.
- [x] Quiz answer keys are separated into a private `quiz_question_answer_keys` table/schema with no student direct access.
- [x] `learning_progress` uses separate partial unique indexes for `document_id IS NULL` and `document_id IS NOT NULL`.
- [x] Foreign-key deletion behavior and soft-delete versus trusted hard-purge behavior are documented.
- [x] Conversation scope pins a resolved `document_version_id` and validates the composite document/version relationship.
- [x] API request/response schemas include field types, requiredness, nullability, constraints, and examples for the required contract set.
- [x] SSE event names, sequence behavior, terminal events, disconnect handling, and persistence behavior are documented.
- [x] RLS SELECT/INSERT/UPDATE/DELETE policy requirements are documented for every database table, including answer keys and claim mappings.
- [x] Student, worker, and backend service-role permissions are separated.
- [x] Chroma filters are explicitly documented as non-authoritative and followed by PostgreSQL ownership validation.
- [x] Worker claiming, leases, heartbeats, retries, backoff, idempotency, dead-letter state, crash recovery, and reconciliation are documented.
- [x] Local development, hackathon demonstration, and future production deployment tiers are separated.
- [x] Production ChromaDB and Ollama hosting remain pending where hardware, privacy, or capacity information is unavailable.
- [x] All ten ADRs were reviewed for database, retrieval, worker, deployment, and technology consistency.

Refinement review result: **Documentation issues corrected; project-owner approval remains unchecked.**

## Approval record

Project owner: ______________________________

Approval decision: ___________________________

Date: _______________________________________

Comments or required changes: ________________

## Phase 02 gate

Phase 02 may begin only when:

- [ ] The project owner has approved this checklist.
- [ ] Any required changes are reflected in the architecture documents.
- [ ] The deployment, Chroma persistence, OCR, and image-generation decisions are explicitly accepted.
- [ ] The project owner gives explicit authorization to begin Authentication & Student Management.
