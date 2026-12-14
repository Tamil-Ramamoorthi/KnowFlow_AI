# KnowFlow AI Implementation Roadmap

## Phase 01 — Project Planning & System Design

### Objectives

Approve architecture, contracts, security boundaries, evaluation rules, and deployment assumptions.

### Tasks

- Review this documentation set.
- Approve stack and limits.
- Review ERD and RLS matrix.
- Review API contracts.
- Define evaluation fixture format.
- Define environment-variable contract.
- Approve deployment topology and Chroma persistence strategy.

### Dependencies

None.

### Deliverables

- Approved architecture.
- Documentation and ADRs.
- Phase 01 approval record.

### Acceptance criteria

- All mandatory decisions are approved.
- No critical security or ownership ambiguity remains.
- Project owner explicitly authorizes Phase 02.

### Testing requirements

- Documentation consistency review.
- ERD/API/RLS cross-check.
- Threat-model review.

## Phase 02 — Authentication & Student Management

Objectives: Google login, protected routes, JWT validation, profiles, and RLS.

Tasks: configure Supabase Auth, implement auth context, profile lifecycle, authorization dependencies, and auth tests.

Dependencies: Phase 01.

Deliverables: working authenticated shell, profile API, RLS policies, auth test suite.

Acceptance criteria: users can sign in/out; unauthenticated requests fail; cross-user reads fail; service keys remain server-side.

Testing: JWT unit tests, RLS integration tests, protected-route tests, expired-session tests.

## Phase 03 — Document Upload & Processing

Objectives: private PDF/DOCX/PPTX upload, validation, versioning, extraction, and queue state.

Tasks: upload intents, private paths, format validation, parsers, page mapping, job claiming, status transitions, retry rules.

Dependencies: Phases 01–02.

Deliverables: document lifecycle, processing status, extraction fixtures, failure states.

Acceptance criteria: valid files reach processing; invalid files are rejected; page/slide references persist; jobs are idempotent.

Testing: parser fixtures, malformed-file tests, ownership tests, concurrent job-claim tests.

## Phase 04 — Embeddings & Vector Database

Objectives: embed canonical chunks and index them in ChromaDB.

Tasks: Ollama adapter, batching, dimension validation, collection naming, deterministic IDs, upsert/reconciliation.

Dependencies: Phase 03.

Deliverables: vector index, health checks, rebuild procedure.

Acceptance criteria: all ready chunks have valid vectors; model/dimension mismatch fails safely; retry is idempotent.

Testing: adapter mocks, dimension tests, Chroma integration tests, reconciliation tests.

## Phase 05 — Advanced RAG Retrieval Engine

Objectives: reliable hybrid retrieval and context selection.

Tasks: query preprocessing, dense search, PostgreSQL lexical search, RRF, deduplication, reranking, context budgeting.

Dependencies: Phase 04.

Deliverables: retrieval service, diagnostics, baseline metrics.

Acceptance criteria: selected scope and ownership are enforced; evidence maps to pages; initial Recall@10 target is evaluated.

Testing: retrieval unit tests, adversarial scope tests, evaluation dataset runs.

## Phase 06 — Evidence-Based Answer Generation

Objectives: generate structured, cited, streamable answers.

Tasks: prompt boundaries, output schemas, citation labels, normal mode, streaming events, message persistence.

Dependencies: Phase 05.

Deliverables: chat generation service and contract tests.

Acceptance criteria: fabricated citation labels are rejected; no-evidence questions are qualified or refused; terminal stream events are reliable.

Testing: structured-output tests, streaming contract tests, prompt-injection fixtures.

## Phase 07 — Confidence & Answer Verification

Objectives: claim-level support, contradiction detection, and grounding classification.

Tasks: claim extraction, evidence checks, verifier adapter, citation validation, regeneration/abstention policy.

Dependencies: Phase 06.

Deliverables: verification report and grounding categories.

Acceptance criteria: grounding is not embedding similarity; unsupported material claims are removed, qualified, or cause abstention; chain-of-thought is not exposed.

Testing: labeled claim fixtures, contradiction cases, citation precision/recall tests.

## Phase 08 — Chatbot Interface & Think Mode

Objectives: complete conversational learning workflow.

Tasks: conversation UI, document selector, normal/Think Mode, evidence panel, citation navigation, retry states.

Dependencies: Phases 06–07.

Deliverables: chat experience and Think Mode summary.

Acceptance criteria: users can understand source scope; Think Mode performs additional checks; citations resolve correctly.

Testing: component tests, browser flow tests, accessibility checks, stream interruption tests.

## Phase 09 — AI Learning Studio

Objectives: grounded quizzes, topic explanations, mind maps, and optional image generation.

Tasks: quiz generation/validation, grading, explanation service, React Flow mapping, optional image adapter.

Dependencies: Phase 07.

Deliverables: learning studio workflows.

Acceptance criteria: quiz questions are evidence-backed; answers reveal only after submission; mind map nodes have source references; image generation is isolated and optional.

Testing: question ambiguity tests, grading tests, JSON schema tests, UI interaction tests.

## Phase 10 — Learning Analytics & Personalization

Objectives: turn attempts into topic progress and recommendations.

Tasks: attempt persistence, aggregation, mastery updates, weak-topic detection, recommendation rules.

Dependencies: Phase 09.

Deliverables: analytics dashboard and recommendation API.

Acceptance criteria: scores are reproducible; recommendations are traceable to behavior; cross-user analytics isolation passes.

Testing: aggregation fixtures, property tests for scoring, authorization tests.

## Phase 11 — Testing, Deployment & Hackathon Submission

Objectives: validate, deploy, monitor, document, and demonstrate the system.

Tasks: test hardening, retrieval evaluation, security review, deployment, health checks, demo data, runbook, submission package.

Dependencies: Phases 01–10.

Deliverables: deployed demo, reports, runbook, architecture presentation, known-limitations list.

Acceptance criteria: core demo is repeatable; no cross-user leakage; citations and abstention are demonstrated; recovery process is documented.

Testing: full unit/integration/E2E suite, evaluation report, load smoke test, dependency outage tests.

