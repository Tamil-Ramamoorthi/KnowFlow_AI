<div align="center">

# KnowFlow AI

**Upload. Understand. Visualize. Master.**

*An evidence-based, RAG-powered intelligent learning assistant that transforms academic documents into grounded answers, verified claims, interactive quizzes, and visual concept maps.*

[![React](https://img.shields.io/badge/React-19.1-1D4ED8?style=flat-square&logo=react&logoColor=white)](https://react.dev/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.9-1E40AF?style=flat-square&logo=typescript&logoColor=white)](https://www.typescriptlang.org/)
[![Vite](https://img.shields.io/badge/Vite-7.1-4F46E5?style=flat-square&logo=vite&logoColor=white)](https://vite.dev/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-059669?style=flat-square&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Python](https://img.shields.io/badge/Python-3.12+-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![Supabase](https://img.shields.io/badge/Supabase-PostgreSQL%20%2B%20Auth-16A34A?style=flat-square&logo=supabase&logoColor=white)](https://supabase.com/)
[![ChromaDB](https://img.shields.io/badge/ChromaDB-1.5.9-D97706?style=flat-square)](https://www.trychroma.com/)
[![Ollama](https://img.shields.io/badge/Ollama-Llama%203.2%20%2B%20Nomic-111827?style=flat-square)](https://ollama.com/)

[GitHub Repository](https://github.com/Tamil-Ramamoorthi/KnowFlow_AI) • [Demo Video](https://lnkd.in/p/dUW_i-By) • [Architecture](#7-system-architecture) • [Setup Guide](#16-installation-and-setup-guide) • [API Reference](#18-api-documentation)

</div>

---

## Table of Contents

- [1. Project Header](#1-project-header)
- [2. Overview](#2-overview)
- [3. Problem Statement](#3-problem-statement)
- [4. Proposed Solution](#4-proposed-solution)
- [5. Key Features](#5-key-features)
- [6. Screenshots and Demo](#6-screenshots-and-demo)
- [7. System Architecture](#7-system-architecture)
- [8. Technology Stack](#8-technology-stack)
- [9. Core AI Technologies Explained](#9-core-ai-technologies-explained)
- [10. Document Processing Pipeline](#10-document-processing-pipeline)
- [11. RAG Pipeline – Detailed Technical Workflow](#11-rag-pipeline--detailed-technical-workflow)
- [12. Think Mode – Evidence Verification](#12-think-mode--evidence-verification)
- [13. Database Design](#13-database-design)
- [14. Project Directory Structure](#14-project-directory-structure)
- [15. Prerequisites](#15-prerequisites)
- [16. Installation and Setup Guide](#16-installation-and-setup-guide)
- [17. Environment Variables Configuration](#17-environment-variables-configuration)
- [18. API Documentation](#18-api-documentation)
- [19. Testing and Quality Assurance](#19-testing-and-quality-assurance)
- [20. Security and Privacy](#20-security-and-privacy)
- [21. Limitations and Known Issues](#21-limitations-and-known-issues)
- [22. Performance and Resource Requirements](#22-performance-and-resource-requirements)
- [23. Future Enhancements](#23-future-enhancements)
- [24. Contributing Guidelines](#24-contributing-guidelines)
- [25. Roadmap](#25-roadmap)
- [26. License](#26-license)
- [27. Author and Contact](#27-author-and-contact)

---

## 1. Project Header

- **Project Name:** KnowFlow AI
- **Tagline:** Upload. Understand. Visualize. Master.
- **Category:** Generative AI, Retrieval-Augmented Generation (RAG), Semantic Search, EdTech, Full-Stack Web Application
- **Developer:** TAMIL R
- **Repository:** [https://github.com/Tamil-Ramamoorthi/KnowFlow_AI](https://github.com/Tamil-Ramamoorthi/KnowFlow_AI)
- **Demo Video:** [https://lnkd.in/p/dUW_i-By](https://lnkd.in/p/dUW_i-By)

KnowFlow AI is a subject-independent, document-grounded AI study workspace built with React, TypeScript, FastAPI, Supabase PostgreSQL/Storage, ChromaDB, and local Ollama models (`nomic-embed-text:latest` and `llama3.2:latest`).

---

## 2. Overview

KnowFlow AI allows students to upload their own lecture notes, textbooks, and slide decks (`PDF`, `DOCX`, and `PPTX`) and turn them into an interactive, verifiable learning environment.

### Why It Was Developed
General-purpose chatbots answer from broad pretraining weights without tying responses to the student's actual course material, often hallucinating missing facts or omitting citations. KnowFlow AI ensures responses, quizzes, explanations, and concept maps remain strictly anchored to PostgreSQL-validated document chunks.

### How It Works at a High Level
1. A student authenticates via Supabase Auth (Email/Password or Google OAuth) and uploads a document (`PDF`, `DOCX`, or `PPTX`).
2. The backend validates format limits, stores the raw file in owner-scoped private Supabase Storage, extracts location-aware text, splits it into overlapping chunks, embeds them with `nomic-embed-text:latest`, and indexes vectors in ChromaDB alongside canonical rows in PostgreSQL.
3. During Chat or Learning Studio generation, queries retrieve dense vector candidates from ChromaDB, validate ownership and active versions against PostgreSQL, rerank results using hybrid semantic + lexical relevance, and generate schema-validated responses with explicit evidence IDs (`[E1]`, `[E2]`).
4. In **Think Mode**, each factual claim in the response is individually audited against its cited chunks and labeled (`SUPPORTED`, `PARTIALLY_SUPPORTED`, `UNSUPPORTED`, `CONTRADICTED`, or `INSUFFICIENT_EVIDENCE`).

### Target Users
- University and college students revising multi-chapter PDFs, lecture slides, and lab notes.
- Self-learners studying technical or non-technical subjects from structured study files.
- Educators or study groups preparing document-grounded revision quizzes and concept maps.

---

## 3. Problem Statement

Students frequently face four interconnected study challenges:

1. **Information Overload in Long Documents:** Searching across 50–200 page textbooks, multi-slide decks, and disparate handouts for specific concepts is slow and fragmented.
2. **Unverified AI Hallucinations:** Standard LLM chatbots fabricate formulas, page numbers, or unsupported explanations when material is missing from notes.
3. **Lack of Traceability:** Even when an answer sounds plausible, learners cannot easily inspect which exact page, slide, or section supports a claim.
4. **Manual Revision Overhead:** Turning study notes into practice MCQs, concise explanations, flashcards, and hierarchical concept maps takes substantial manual effort.

Document-grounded RAG combined with claim verification and automated study artifact generation solves both speed and academic trustworthiness together.

---

## 4. Proposed Solution

KnowFlow AI integrates four pillars into a cohesive student workspace:

| Pillar | Mechanism in KnowFlow AI |
|---|---|
| **Canonical Document Pipeline** | Format validation, page/slide/section extraction, token-window chunking, SHA-256 deduplication, and version-safe indexing. |
| **Hybrid Document-Grounded RAG** | Dense Ollama Nomic embeddings + ChromaDB search + PostgreSQL ownership validation + dynamic lexical/heading reranking + safe abstention on insufficient evidence. |
| **Claim-Level Verification (Think Mode)** | Extracts atomic claims, verifies each claim solely against its mapped evidence chunks, detects contradictions, and surfaces structured status indicators. |
| **Learning Studio** | Generates evidence-cited Quizzes (with hidden backend answer keys and server-side grading), Mind Maps (interactive Level 0–3 DAG/tree with export), AI Explanations, Flashcards, and Practice Questions. |

---

## 5. Key Features

### Document Management (`/app/documents`)
- **Supported Formats:** `.pdf` (`PyMuPDF`), `.docx` (`python-docx`), `.pptx` (`python-pptx`).
- **Upload & Validation:** Enforces size limit (`25 MiB` / `26214400` bytes default), page limit (`200` pages default), MIME inspection, parser readability verification, and private Storage path `{user_id}/{document_id}/{version_id}/{safe_filename}`.
- **Versioning & Recovery:** Tracks `uploading`, `processing`, `ready`, and `failed` states in PostgreSQL (`documents`, `document_versions`, `document_processing_jobs`). Failed reprocessing/versioning preserves the last working `current_version_id`; active uploads warn/track state across navigation.

### AI Chat Workspace (`/app/chat`)
- **Multi-Document Context:** Conversations can be scoped to one or multiple `ready` documents (`conversation_documents`).
- **Conversation History:** Sidebar organizes conversations into **Today**, **Yesterday**, **Previous 7 Days**, and **Older**, with search filtering, inline renaming, and confirmation-guarded deletion.
- **Interactive Citations & Evidence Panel:** Clicking inline citations (`[E1]` / `[1]`) opens the right-side Evidence Panel (responsive drawer on mobile) showing document name, page/slide/section reference, and validated excerpt.
- **Prompt Safeguards:** Retrieved text is injected strictly as untrusted data (`VALIDATED_EVIDENCE_JSON`), preventing document-embedded prompt injection.

### Normal Mode
- Prioritizes clear, complete, Markdown-formatted answers (`ANSWER_ONLY_SYSTEM_PROMPT`) with inline `[E#]` citations mapped strictly to validated chunks.
- Abstains cleanly when retrieved evidence does not answer the question rather than falling back to ungrounded model knowledge.
- Never displays misleading Think Mode verification badges when verification was not executed.

### Think Mode
- Runs evidence-grounded generation plus `AnswerVerificationService` per-claim audit.
- Evaluates each extracted claim independently against only its cited chunks (`_verify_claims_individually` for multi-claim responses) and produces:
  - Per-claim classification (`SUPPORTED`, `PARTIALLY_SUPPORTED`, `UNSUPPORTED`, `CONTRADICTED`, `INSUFFICIENT_EVIDENCE`)
  - Verification summary metrics (`retrieval_relevance`, `evidence_coverage`, `claim_support`, `citation_validity`, `contradiction_free`, `overall_score`)
  - Expandable Claim Verification and Evidence Sources panels without exposing private chain-of-thought.

### Quiz Generator (`/app/learning-studio` → Quiz)
- **Configuration:** Select single or multiple ready documents, choose **Document-wide** or **Topic-specific**, difficulty (`beginner`/`Easy`, `intermediate`/`Medium`, `advanced`/`Hard`), and question count (`5` or `10`).
- **Integrity & Scoring:** Answer keys and explanations remain strictly on the backend until submission (`POST /api/v1/learning/quizzes/{quiz_id}/submit`), preventing client-side inspection. Supports question navigation, unanswered-question confirmation warnings, per-question citation review, and `Retry Quiz` (`POST .../retry`).

### Mind Map Generator (`/app/learning-studio` → Mind Map)
- **Subject-Independent Hierarchies:** Supports single/multi-document scope, `Topic-specific` vs `Document-wide`, and detail depth (`compact`, `standard`, `detailed`) across Level 0 (root) to Level 3 (supporting details).
- **Structural & Evidence Validation:** Strictly enforces a single root node (`parent_id: null`), unique IDs/labels, zero duplicate concepts, zero circular parent links, validated relationship types (`PART_OF`, `LEADS_TO`, `DEPENDS_ON`, `COMPARES_WITH`, `EXAMPLE_OF`, `CAUSES`, `PROCESS_STEP`), and per-node citations.
- **Interactive Visualization & Export:** Smooth SVG Bézier connectors, expand/collapse per node + `Expand all`/`Collapse all`, `Zoom in`/`Zoom out`/wheel zoom, drag-to-pan, `Fit to screen`, `Reset view`, clickable parent/subtopic/relationship Node Details inspector, `Regenerate`, and client-side `SVG`, `PNG`, and `JSON` export.

### Learning Studio Modules (Implemented vs. Pending)

| Module | Route / Tab | Status | Notes |
|---|---|---|---|
| **Quiz Generator** | Learning Studio → Quiz | **Implemented** | Grounded MCQs, hidden answer keys, server grading, citations; uses DB when Phase 09 SQL is applied, else in-memory store. |
| **Mind Map Generator** | Learning Studio → Mind Map | **Implemented** | Level 0–3 interactive graph, cycle/citation checks, zoom/pan/export; uses backend in-memory session store (2h TTL). |
| **AI Explanations** | Learning Studio → Explanations | **Implemented** | `simple` and `detailed` document-grounded explanations with inline source citations. |
| **Flashcards** | Learning Studio → Flashcards | **Implemented** | Grounded Q&A decks with flip interaction, mastery marking, and source citations. |
| **Practice Questions** | Learning Studio → Practice | **Implemented** | Difficulty-configured open/short-answer & evaluation endpoints with model answer comparison and citations. |
| **Dashboard & Profile** | `/app/dashboard`, `/app/profile`, `/app/settings` | **Implemented** | Authenticated workspace navigation, student academic profile management, password reset trigger. |
| **Learning Analytics** | `/app/analytics` | **Partial / UI Placeholder** | Displays live ready-document and conversation counts; quiz mastery/analytics endpoints (`/api/v1/analytics/*`) are deferred to Phase 10. |

---

## 6. Screenshots and Demo

- **Demo Video:** [Watch KnowFlow AI Demo](https://lnkd.in/p/dUW_i-By)

> **Note:** Screenshot image files below are organized placeholders (`docs/images/*.png` does not yet exist in the repository and must be captured/added before expecting inline images on GitHub).

| Screen | Placeholder Path | What It Shows |
|---|---|---|
| Landing Page | `![Landing Page](docs/images/landing-page.png)` | Product overview, KnowFlow AI SVG branding, sign-in & onboarding entry |
| Student Dashboard | `![Dashboard](docs/images/dashboard.png)` | Workspace overview and quick navigation to Learning Studio, Chat, and Profile |
| My Documents | `![Document Upload](docs/images/document-upload.png)` | PDF/DOCX/PPTX drag-and-drop upload, ingestion status, versioning, and delete controls |
| AI Chat (Normal Mode) | `![AI Chat](docs/images/ai-chat.png)` | Markdown answer with clickable `[E1]` citations and right-hand Evidence Panel |
| Think Mode Verification | `![Think Mode](docs/images/think-mode.png)` | Overall verification status, confidence indicators, and claim-by-claim audit cards |
| Quiz Generator | `![Quiz Generator](docs/images/quiz-generator.png)` | Topic/difficulty/count setup, interactive MCQ view, score summary, and citations |
| Interactive Mind Map | `![Mind Map](docs/images/mind-map.png)` | Pan/zoom SVG hierarchy canvas, Node Details panel, and SVG/PNG/JSON export controls |

---

## 7. System Architecture

KnowFlow AI separates stateless vector similarity search (ChromaDB) from authoritative relational access control (Supabase PostgreSQL) and local LLM/embedding inference (Ollama).

```mermaid
flowchart LR
    U["Student Browser"] -->|"HTTPS / REST + JWT"| FE["React + TypeScript + Vite<br/>Frontend (port 5173)"]
    FE -->|"/api/v1/*"| API["FastAPI Backend<br/>(port 8000)"]

    subgraph BE["Backend Services"]
        AUTH["JWT & Ownership Verification<br/>(JWKS / Auth Dependencies)"]
        DOC["Document Validation, Extraction<br/>& Chunking (PyMuPDF/docx/pptx)"]
        EMB["Embedding Service"]
        RET["Hybrid Retrieval &<br/>Canonical Validator"]
        GEN["Grounded Generation<br/>& Output Validators"]
        VER["Think Mode<br/>Verification Service"]
        LS["Learning Studio<br/>Quiz / MindMap / Flashcards"]
    end

    API --> AUTH --> DOC & RET & LS
    DOC --> EMB
    RET --> GEN
    GEN -->|"Normal Mode"| FE
    GEN -->|"Think Mode"| VER --> FE
    RET --> LS --> FE

    subgraph SUPA["Supabase (Authoritative Store)"]
        PG[("PostgreSQL + RLS<br/>profiles, documents, chunks,<br/>conversations, messages, citations")]
        ST[("Private Storage Bucket<br/>'documents'")]
    end

    subgraph LOCAL_AI["AI & Vector Runtime"]
        OL["Ollama Server (port 11434)<br/>nomic-embed-text:latest | llama3.2:latest"]
        CH[("ChromaDB HTTP Server (port 8001)<br/>Collection: knowflow_chunks")]
    end

    DOC -->|"Store raw file"| ST
    DOC -->|"Canonical metadata & chunks"| PG
    EMB -->|"Generate 768-d vectors"| OL
    EMB -->|"Upsert vectors"| CH
    RET -->|"Semantic query"| CH
    RET -->|"Verify ownership & ready status"| PG
    GEN & VER & LS -->|"Structured JSON generation"| OL
    AUTH -->|"JWKS verification"| PG
```

### Component Communication Overview
- **Frontend → Backend:** Communicates exclusively over JSON REST (`/api/v1/*`) using bearer JWT tokens issued by Supabase Auth (handled centrally in `frontend/src/lib/api.ts`).
- **Supabase Client vs. Server Role:** Browser clients authenticate via `VITE_SUPABASE_URL` + `VITE_SUPABASE_ANON_KEY`; privileged writes (assistant messages, verified claims, citations, server-scored quiz sessions) use `SUPABASE_SERVICE_ROLE_KEY` exclusively on the backend.
- **Vector Index Isolation:** ChromaDB stores vector embeddings and chunk metadata for fast ANN search, but PostgreSQL (`public.document_chunks` + `document_versions` + `documents`) is always consulted before any chunk enters a prompt.

---

## 8. Technology Stack

All versions and libraries below are verified directly from `frontend/package.json`, `backend/pyproject.toml`, and `backend/app/config/settings.py`.

| Layer | Technology | Version | Role & Where Used |
|---|---|---|---|
| **Frontend UI** | React + React DOM | `^19.1.0` | Component UI (`frontend/src/`) |
| **Language** | TypeScript | `^5.9.2` | Strict type safety across SPA (`frontend/src/types/`) |
| **Build Tool** | Vite (`@vitejs/plugin-react`) | `^7.1.3` | Dev server & production bundling (`frontend/vite.config.ts`) |
| **Styling** | Tailwind CSS + PostCSS + Autoprefixer | `^3.4.17` | White & cobalt-blue (`#1D4ED8`) SaaS styling (`frontend/tailwind.config.ts`) |
| **Routing** | React Router DOM | `^7.8.2` | Protected & public SPA routing (`frontend/src/app/App.tsx`) |
| **Auth Client** | `@supabase/supabase-js` | `^2.57.0` | Email/password & Google OAuth session management (`frontend/src/lib/supabase.ts`) |
| **Backend API** | FastAPI + Uvicorn | `>=0.115,<1.0` | Async REST endpoints & OpenAPI/Swagger UI (`backend/app/main.py`) |
| **Runtime** | Python | `>=3.12` | Core backend runtime |
| **Validation** | Pydantic & `pydantic-settings` | `v2` (`>=2.6,<3.0`) | Request/response schemas & `.env` settings (`backend/app/config/settings.py`) |
| **HTTP Client** | HTTPX | `>=0.27,<1.0` | Async PostgREST / Storage / Ollama HTTP calls |
| **Auth Security** | `PyJWT[crypto]` | `>=2.9,<3.0` | JWKS RS256/ES256 JWT verification (`backend/app/auth/jwt.py`) |
| **Document Parsing** | `PyMuPDF` (`fitz`), `python-docx`, `python-pptx` | `>=1.24` / `>=1.1` / `>=1.0` | PDF page, DOCX section/table, and PPTX slide extraction (`backend/app/ingestion/`) |
| **Embeddings** | Ollama `nomic-embed-text:latest` | `768`-dim | Dense text vectorization (`backend/app/embeddings/`) |
| **LLM Inference** | Ollama `llama3.2:latest` | Local model | Answer generation, claim verification, Learning Studio (`backend/app/integrations/ollama/`) |
| **Vector DB** | ChromaDB | `1.5.9` | Cosine-similarity chunk search (`backend/app/integrations/chroma/`) |
| **Database & Storage** | Supabase PostgreSQL + Storage | Hosted / Cloud | Canonical metadata, RLS, conversations, citations, private files (`supabase/`) |
| **Testing** | Pytest (`pytest-asyncio`) & Vitest (`@testing-library/react`, `jsdom`) | `>=8.3` / `^3.2.4` | Backend unit/integration tests & frontend component tests |

---

## 9. Core AI Technologies Explained

1. **Generative AI & Large Language Models (`llama3.2:latest`):** Generates structured Markdown answers, atomic claims, MCQs, hierarchical concept maps, explanations, flashcards, and practice questions using constrained JSON schemas via Ollama.
2. **Retrieval-Augmented Generation (RAG):** Instead of querying the LLM's parametric memory alone, KnowFlow AI injects validated excerpts from the student's uploaded documents (`VALIDATED_EVIDENCE_JSON`), grounding outputs in source material.
3. **Vector Embeddings (`nomic-embed-text:latest`):** Maps document chunks and user questions into 768-dimensional dense vectors (`EMBEDDING_DIMENSION=768`), allowing semantically related passages to match even when exact phrasing differs.
4. **Semantic Search (ChromaDB):** Computes cosine distance in vector space and converts distance to similarity scores (`RAG_SIMILARITY_THRESHOLD=0.35`).
5. **Hybrid Retrieval (`backend/app/retrieval/rerank.py`):** Combines dense semantic similarity with domain-neutral lexical & structural scoring:
   $$\text{HybridScore} = \text{similarity\_score} + 0.35 \times \text{query\_lexical\_score}$$
   where `query_lexical_score` weights IDF-normalized term coverage (`0.00–0.30`), term frequency density (`0.00–0.20`), and topic-phrase / Markdown heading / chunk-defined acronym alignment (`0.00–0.45`).
6. **Context Window Management:** Retrieval selects top deduplicated chunks bounded by `RAG_MAX_RETRIEVAL_RESULTS=10` and `RAG_MAX_CONTEXT_TOKENS=6000`, ensuring multi-document and multi-topic representation fits comfortably within `LLM_CONTEXT_TOKENS=8192`.
7. **Evidence-Based Generation & Citation Mapping:** Every claim or generated artifact must reference only provided `E1..En` identifiers. Unknown or fabricated citation IDs raise domain errors and trigger safe retries or abstention.
8. **Claim-Level Verification & Hallucination Reduction:** Think Mode audits each claim independently against its cited chunks at `VERIFICATION_TEMPERATURE=0.0`, catching unsupported extrapolations and direct contradictions before presenting trust indicators to the student.

---

## 10. Document Processing Pipeline

```mermaid
flowchart TD
    A["Upload PDF / DOCX / PPTX<br/>(<= 25 MiB, <= 200 pages)"] --> B["DocumentValidator<br/>Extension, MIME, Header, Parser Check"]
    B -->|"Fail"| ERR["Reject with Safe Validation Error<br/>(Preserve existing ready version)"]
    B -->|"Pass"| C["Compute SHA-256 & Check Duplicates"]
    C --> D["Upload Raw File to Private Supabase Storage<br/>{user_id}/{document_id}/{version_id}/{filename}"]
    D --> E["Format-Aware Extraction"]
    E -->|"PDF (PyMuPDF)"| E1["Extract Pages + page_start / page_end"]
    E -->|"DOCX (python-docx)"| E2["Extract Paragraphs & Tables + section_path"]
    E -->|"PPTX (python-pptx)"| E3["Extract Slide Text + slide_number"]
    E1 & E2 & E3 --> F["Text Cleaning & Normalization"]
    F --> G["Word/Token Window Chunking<br/>Target: 450 | Overlap: 75 | Min: 80 | Max: 900"]
    G --> H["Deterministic UUID5 Chunk ID + Content SHA-256"]
    H --> I["Batch Embed via Ollama<br/>nomic-embed-text:latest (batch_size=32)"]
    I --> J["Upsert Vectors to ChromaDB<br/>(knowflow_chunks)"]
    J --> K["Persist Canonical Chunks &<br/>Mark Document Version 'ready' in PostgreSQL"]
```

### Format Handling & Chunking Configuration
- **PDF (`.pdf`):** Extracts per-page text blocks with exact page ranges (`pdf_page`). Enforces `DOCUMENT_MAX_PAGES=200`.
- **DOCX (`.docx`):** Preserves structural headings, section paths, paragraphs, and table cell text (`docx_section_paragraph`).
- **PPTX (`.pptx`):** Extracts slide titles and body/note text indexed by slide number (`pptx_slide`).
- **Chunking Parameters (`backend/app/config/settings.py`):**
  - `RAG_CHUNK_TARGET_TOKENS=450` (word-token window)
  - `RAG_CHUNK_OVERLAP_TOKENS=75` (sliding overlap preserving cross-boundary continuity)
  - `RAG_CHUNK_MIN_TOKENS=80` / `RAG_CHUNK_MAX_TOKENS=900`

---

## 11. RAG Pipeline – Detailed Technical Workflow

```mermaid
sequenceDiagram
    actor User as Student
    participant FE as React Frontend
    participant API as FastAPI Chat / Learning API
    participant EMB as Ollama Embeddings
    participant CHR as ChromaDB (:8001)
    participant PG as Supabase PostgreSQL
    participant LLM as Ollama Llama 3.2 (:11434)

    User->>FE: Ask question (Normal or Think Mode)
    FE->>API: POST /api/v1/conversations/{id}/messages + JWT
    API->>PG: Verify conversation & pinned document ownership
    API->>EMB: Embed normalized query (nomic-embed-text)
    API->>CHR: Query top-K candidates (scoped by doc/version IDs)
    CHR-->>API: Candidate chunk IDs + cosine distances
    API->>API: Filter by similarity >= 0.35
    API->>PG: validate_candidates(user, chunk_ids, doc_ids, version_ids)
    PG-->>API: Authoritative ready chunks + ownership confirmation
    API->>API: Deduplicate SHA-256 & hybrid rerank (sim + 0.35 * lexical)
    alt No validated chunks remain
        API-->>FE: Safe abstention (insufficient_evidence: true)
    else Validated evidence bundle (E1..En)
        API->>LLM: Prompt with untrusted evidence JSON + schema rules
        LLM-->>API: Answer + claims + E# citations
        API->>API: Validate & align citation IDs (reject unknown IDs)
        opt Think Mode enabled
            API->>LLM: Independent claim audit (temp=0.0)
            LLM-->>API: SUPPORTED / PARTIAL / UNSUPPORTED / CONTRADICTED
        end
        API->>PG: Persist messages, message_claims, message_citations (service_role)
        API-->>FE: Answer, citations, & verification summary
    end
```

### Canonical PostgreSQL vs. ChromaDB Separation
In KnowFlow AI, **ChromaDB is never treated as an authorization source**. Any chunk ID returned by vector similarity search must pass `SupabaseDocumentValidationRepository.validate_candidates`, which checks in PostgreSQL that:
1. The document belongs to the authenticated user (`owner_id = user.id`).
2. The document is not soft-deleted (`deleted_at IS NULL`) and has `status = 'ready'`.
3. The chunk belongs to the requested or active `current_version_id`.

---

## 12. Think Mode – Evidence Verification

Think Mode transforms a generated RAG response into an auditable claim breakdown without exposing internal model chain-of-thought.

```mermaid
flowchart LR
    ANS["Generated Answer + Citations [E1..En]"] --> CHK{"Claims & Citations<br/>Present?"}
    CHK -->|"Abstained / Uncited"| DET["Deterministic Status:<br/>INSUFFICIENT_EVIDENCE (score 0.0)"]
    CHK -->|"Single Claim"| BATCH["Single Structured<br/>Verification Call"]
    CHK -->|"Multiple Claims"| IND["Per-Claim Independent Audit<br/>(Isolates each claim + its mapped E# chunks)"]
    BATCH & IND --> VAL["Strict Citation Scope &<br/>Classification Consistency Validation"]
    VAL --> AGG["Compute Status & Transparency Metrics"]
```

### Claim Classification Labels (`app/schemas/verification.py`)
- `SUPPORTED` (weight `1.0`) — Claim is directly supported by its cited evidence IDs.
- `PARTIALLY_SUPPORTED` (weight `0.5`) — Evidence supports part of the claim, with gaps or missing qualifiers.
- `UNSUPPORTED` (weight `0.0`) — Cited evidence does not substantiate the claim.
- `CONTRADICTED` (weight `0.0`) — Cited evidence conflicts with the claim (forces overall status `CONTRADICTED`).
- `INSUFFICIENT_EVIDENCE` (weight `0.0`) — Evidence does not provide enough information to judge.

### Overall Summary Statuses
- `VERIFIED` • `PARTIALLY_VERIFIED` • `UNVERIFIED` • `CONTRADICTED` • `INSUFFICIENT_EVIDENCE`

### Confidence Indicators Caveat
`VerificationSummary.confidence` reports five normalized sub-indicators combining to:
$$\text{overall\_score} = 0.20\,\text{retrieval\_relevance} + 0.20\,\text{evidence\_coverage} + 0.35\,\text{claim\_support} + 0.15\,\text{citation\_validity} + 0.10\,\text{contradiction\_free}$$
Similarity scores and `overall_score` measure retrieval/alignment heuristics rather than calibrated statistical probabilities of real-world truth—highlighted explicitly inside the backend status summary itself.

---

## 13. Database Design

All SQL schemas reside under `supabase/migrations/` and `supabase/storage/`. Row Level Security (`RLS`) is enabled on all public application tables.

```mermaid
erDiagram
    profiles {
        uuid id PK
        text full_name
        text academic_level
        text learning_goal
    }
    documents {
        uuid id PK
        uuid owner_id FK
        text title
        text status
        uuid current_version_id
        timestamptz deleted_at
    }
    document_versions {
        uuid id PK
        uuid document_id FK
        int version_number
        text storage_path
        bigint byte_size
        text status
    }
    document_chunks {
        uuid id PK
        uuid document_id FK
        uuid document_version_id FK
        int chunk_index
        text content_sha256
        jsonb source_location
    }
    document_processing_jobs {
        uuid id PK
        uuid document_id FK
        uuid document_version_id FK
        text status
    }
    conversations {
        uuid id PK
        uuid owner_id FK
        text title
        text default_mode
        boolean is_archived
    }
    conversation_documents {
        uuid conversation_id FK
        uuid document_id FK
    }
    messages {
        uuid id PK
        uuid conversation_id FK
        text role
        text content
        text mode
        jsonb verification_report
    }
    message_claims {
        uuid id PK
        uuid message_id FK
        text claim_text
        text classification
    }
    message_citations {
        uuid id PK
        uuid message_id FK
        uuid chunk_id FK
        text evidence_label
    }
    message_claim_citations {
        uuid claim_id FK
        uuid citation_id FK
    }

    documents ||--o{ document_versions : "versions"
    documents ||--o{ document_chunks : "chunks"
    document_versions ||--o{ document_chunks : "versioned_chunks"
    document_versions ||--o{ document_processing_jobs : "jobs"
    conversations ||--o{ conversation_documents : "pinned_scope"
    documents ||--o{ conversation_documents : "referenced_in"
    conversations ||--o{ messages : "history"
    messages ||--o{ message_claims : "think_mode_claims"
    messages ||--o{ message_citations : "evidence_refs"
    document_chunks ||--o{ message_citations : "cites"
    message_claims ||--o{ message_claim_citations : "links"
    message_citations ||--o{ message_claim_citations : "linked_by"
```

### Migration Status & RLS Overview

| File | Tables / Resources | Status |
|---|---|---|
| `202612130001_phase02_profiles.sql` | `public.profiles` + owner RLS | **Core / Required** |
| `2026121300015_canonical_document_schema.sql` | `documents`, `document_versions`, `document_chunks`, `document_processing_jobs` + owner RLS | **Core / Required** |
| `202612130002_phase08_conversations.sql` | `conversations`, `conversation_documents`, `messages`, `message_claims`, `message_citations`, `message_claim_citations` + owner RLS | **Core / Required** |
| `supabase/storage/private_documents_bucket.sql` | Private `documents` Storage bucket (25 MiB, PDF/DOCX/PPTX) + path-prefix RLS | **Core / Required** |
| `202612140001_phase09_learning_studio.sql` | `learning_quizzes`, `learning_quiz_questions`, `learning_practice_sessions`, `learning_practice_questions` (answer keys protected via RLS) | **Created / Pending Remote Application** *(backend gracefully uses in-memory fallback when absent)* |

> **Mind Map Session Persistence:** Dedicated Mind Map SQL tables do not yet exist in Supabase migrations; Mind Map `GET` and `regenerate` sessions use an owner-scoped in-memory TTL store (`_MindMapMemoryStore`).

---

## 14. Project Directory Structure

```text
KnowFlow-AI/
├── .env.example                      # Environment variable template (safe placeholders only)
├── .gitignore                        # Excludes .env, node_modules, venvs, caches, dist, DB dumps
├── README.md                         # Project documentation
├── backend/
│   ├── pyproject.toml                # FastAPI, PyJWT, ChromaDB, PyMuPDF, python-docx, python-pptx, pytest config
│   ├── app/
│   │   ├── main.py                   # FastAPI entrypoint, CORS, exception handlers, /api/v1 routers & health routes
│   │   ├── auth/                     # JWT JWKS verification, get_current_user, /auth/me, /auth/capabilities
│   │   ├── chat/                     # Normal & Think Mode orchestration (ChatOrchestrationService)
│   │   ├── config/                   # Pydantic Settings & validation rules
│   │   ├── conversations/            # Conversation CRUD & cursor-paginated message history
│   │   ├── documents/                # Upload, versioning, reprocessing, deletion service & routes
│   │   ├── embeddings/               # Ollama Nomic batch embedding & Chroma indexing pipeline
│   │   ├── features/learning/        # Quiz, Mind Map, Explanation, Flashcards, Practice generators & validators
│   │   ├── generation/               # Grounded AnswerGenerationService, prompts, citation mapping
│   │   ├── ingestion/                # Format validation, PDF/DOCX/PPTX extraction, cleaning, chunking
│   │   ├── integrations/             # Chroma HTTP/local repository & Ollama async/sync clients
│   │   ├── middleware/               # X-Request-ID tracing middleware
│   │   ├── profiles/                 # Student profile read/update service
│   │   ├── repositories/             # Supabase PostgREST repositories (documents, conversations, messages, profiles)
│   │   ├── retrieval/                # Hybrid dense + lexical retrieval & PostgreSQL canonical validator
│   │   ├── schemas/                  # Shared Pydantic request/response contracts
│   │   └── verification/             # Think Mode AnswerVerificationService & claim audit prompt builder
│   └── tests/
│       ├── unit/                     # 151 unit tests (chat, documents, embeddings, generation, learning, retrieval, verification, SQL checks)
│       └── integration/              # Optional Chroma & Ollama live integration tests
├── frontend/
│   ├── index.html                    # Root HTML referencing /favicon.svg
│   ├── package.json                  # React 19, Vite, Tailwind, Vitest dependencies & scripts
│   ├── public/favicon.svg            # KnowFlow AI SVG icon favicon
│   ├── src/
│   │   ├── app/App.tsx               # Route definitions (/ , /sign-in, /app/dashboard, /app/documents, /app/chat, /app/learning-studio, etc.)
│   │   ├── components/
│   │   │   ├── Logo.tsx              # KnowFlow AI programmatic SVG logo (full, horizontal, icon)
│   │   │   ├── layout/               # AppShell & AppSidebar navigation
│   │   │   └── learning-studio/      # Quiz, MindMapWorkspace, Explanation, Flashcard, Practice components
│   │   ├── features/
│   │   │   ├── auth/                 # Sign-in, signup, forgot/reset password, OAuth callback, dev harness
│   │   │   ├── chat/                 # ChatPage, ChatSidebar, ChatInput, MessageList, EvidencePanel, VerificationPanel
│   │   │   ├── dashboard/            # Student dashboard
│   │   │   ├── documents/            # MyDocumentsPage & persistent upload context
│   │   │   ├── profile/              # Academic profile management
│   │   │   ├── analytics/            # Phase 10 placeholder reading real document/conversation counts
│   │   │   └── settings/             # Account security & password reset settings
│   │   ├── lib/                      # Typed API client & Supabase browser client
│   │   ├── pages/                    # LandingPage.tsx & LearningStudio.tsx
│   │   ├── routes/                   # ProtectedRoute & PublicOnlyRoute
│   │   ├── services/                 # learningStudioService.ts
│   │   └── types/                    # TypeScript interfaces for auth, chat, learning studio
│   └── tests/                        # Vitest component & service test suites
├── supabase/
│   ├── migrations/                   # Phase 02, Canonical Documents, Phase 08 Conversations, Phase 09 Learning SQL
│   └── storage/                      # Private 'documents' bucket & Storage RLS SQL
└── docs/
    ├── architecture/                 # Architecture docs & ADRs (ADR-001 through ADR-010)
    ├── development/                  # Phase engineering & stabilization reports
    └── evaluation/                   # Evaluation strategy docs
```

---

## 15. Prerequisites

### Mandatory
- **Operating System:** Windows 10/11 (with WSL2 Ubuntu recommended for ChromaDB/Vite when Windows Application Control blocks native binaries) or Linux/macOS.
- **Python:** `3.12+`
- **Node.js & npm:** Node `20+` LTS and npm
- **Ollama:** Installed locally with models pulled:
  - `nomic-embed-text:latest`
  - `llama3.2:latest`
- **ChromaDB (`1.5.9`):** Running via HTTP (`CHROMA_MODE=remote`, port `8001`).
- **Supabase Project:** PostgreSQL database, Auth enabled, and Private Storage configured.

### Optional / Hardware Recommendations
- **RAM:** 8 GB minimum; 16 GB+ recommended when running Ollama `llama3.2:latest` alongside ChromaDB, FastAPI, and Vite simultaneously.
- **GPU:** NVIDIA/Apple Silicon acceleration significantly speeds up Ollama structured generation and Think Mode verification; CPU inference is supported at higher latency (`LLM_TIMEOUT_SECONDS=120`).
- **Google OAuth Credentials:** Needed only if enabling Google Sign-In in Supabase Auth.

---

## 16. Installation and Setup Guide

### Step 1: Clone the Repository
```bash
git clone https://github.com/Tamil-Ramamoorthi/KnowFlow_AI.git
cd KnowFlow_AI
```

### Step 2: Configure Environment Variables
Create root `.env` from `.env.example` and populate your Supabase credentials (never commit `.env`):
```powershell
Copy-Item .env.example .env
```
Create `frontend/.env` containing **only public Vite variables** (`VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY`, `VITE_API_URL`, and optional `VITE_AUTH_REDIRECT_URL`). Never place `SUPABASE_SERVICE_ROLE_KEY` in `frontend/.env`.

### Step 3: Set Up Supabase (PostgreSQL & Private Storage)
In your Supabase SQL Editor, execute the migrations in strict dependency order:
1. `supabase/migrations/202612130001_phase02_profiles.sql`
2. `supabase/migrations/2026121300015_canonical_document_schema.sql`
3. `supabase/migrations/202612130002_phase08_conversations.sql`
4. `supabase/storage/private_documents_bucket.sql`
5. *(Optional for durable quiz/practice DB persistence)* `supabase/migrations/202612140001_phase09_learning_studio.sql`

> If Supabase `service_role` needs explicit table privileges on `profiles`, verify `GRANT ALL ON TABLE public.profiles TO service_role;` in SQL Editor. Enable Email Auth (and optional Google OAuth with redirect URL `http://localhost:5173/auth/callback`) in Supabase Authentication settings.

### Step 4: Set Up Ollama Models
Start Ollama and pull the exact embedding and generation models configured in `.env.example`:
```bash
ollama pull nomic-embed-text:latest
ollama pull llama3.2:latest
ollama list
```
Verify Ollama API responsiveness:
```bash
curl http://127.0.0.1:11434/api/tags
```

### Step 5: Set Up ChromaDB (WSL / Remote HTTP Mode)
When running on Windows with strict Application Control policies, run ChromaDB inside WSL Ubuntu rather than disabling Windows security controls:
```bash
# Inside WSL Ubuntu
python3 -m venv ~/knowflow-chroma/.venv
source ~/knowflow-chroma/.venv/bin/activate
pip install chromadb==1.5.9
chroma run --path ~/knowflow-chroma/data --host 0.0.0.0 --port 8001
```
Keep `CHROMA_MODE=remote`, `CHROMA_SERVER_HOST=localhost`, `CHROMA_SERVER_PORT=8001` in `.env`.

### Step 6: Backend Setup
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[test]"
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### Step 7: Frontend Setup & Verification URLs
```powershell
cd frontend
npm install
npm run dev
```

Once all services are running:
- **Frontend App:** `http://localhost:5173`
- **Backend API Base:** `http://127.0.0.1:8000/api/v1`
- **Swagger / OpenAPI Docs:** `http://127.0.0.1:8000/docs`
- **Readiness Endpoint:** `http://127.0.0.1:8000/api/v1/health/ready`
- **ChromaDB Heartbeat:** `http://127.0.0.1:8001/api/v2/heartbeat`
- **Ollama Tags Endpoint:** `http://127.0.0.1:11434/api/tags`

---

## 17. Environment Variables Configuration

All variables below are verified against `backend/app/config/settings.py`, `frontend/src/lib/`, and `.env.example`.

### Frontend Variables (`frontend/.env`)
| Variable | Purpose | Required | Example |
|---|---|---|---|
| `VITE_SUPABASE_URL` | Public Supabase project URL | Yes | `https://your-project.supabase.co` |
| `VITE_SUPABASE_ANON_KEY` | Public Supabase anonymous key (client RLS) | Yes | `your-public-anon-key` |
| `VITE_API_URL` | FastAPI `/api/v1` base URL | Yes | `http://localhost:8000/api/v1` |
| `VITE_AUTH_REDIRECT_URL` | Explicit OAuth/email verification redirect override | No | `http://localhost:5173/auth/callback` |
| `VITE_DEV_AUTH_HARNESS` | Local-only development auth bypass flag | No (`false` default) | `false` |

### Backend, Supabase, AI & Vector Variables (root `.env`)
| Variable | Purpose | Required | Example / Default |
|---|---|---|---|
| `API_ENVIRONMENT` | Runtime mode (`development`, `test`, `production`) | Yes | `development` |
| `DEV_AUTH_HARNESS_ENABLED` | Local dev test user override (fails closed outside `development`) | No | `false` |
| `API_CORS_ORIGINS` | Allowed frontend CORS origins (comma-separated or JSON) | Yes | `http://localhost:5173` |
| `API_REQUEST_TIMEOUT_SECONDS` | Outbound repository HTTP timeout (`0 < x <= 60`) | No | `10` |
| `SUPABASE_URL` | Supabase REST/Storage base URL | Yes | `https://your-project.supabase.co` |
| `SUPABASE_ANON_KEY` | Supabase anon key | Yes | `your-public-anon-key` |
| `SUPABASE_SERVICE_ROLE_KEY` | **PRIVATE** server-only credential for trusted DB/Storage writes | Yes | `server-only-service-role-key` |
| `SUPABASE_JWT_ISSUER` | Expected JWT `iss` claim (auto-derived if omitted) | Auto/Yes | `https://your-project.supabase.co/auth/v1` |
| `SUPABASE_JWKS_URL` | Public JWKS endpoint for JWT signature check (auto-derived) | Auto/Yes | `https://your-project.supabase.co/auth/v1/.well-known/jwks.json` |
| `SUPABASE_JWT_AUDIENCE` | Expected JWT `aud` claim | No | `authenticated` |
| `DOCUMENT_STORAGE_BUCKET` | Private Supabase Storage bucket name | No | `documents` |
| `DOCUMENT_MAX_BYTES` | Maximum upload file size in bytes (25 MiB) | No | `26214400` |
| `DOCUMENT_MAX_PAGES` | Maximum PDF pages allowed | No | `200` |
| `RAG_CHUNK_TARGET_TOKENS` | Target tokens/words per chunk | No | `450` |
| `RAG_CHUNK_OVERLAP_TOKENS` | Overlapping tokens between adjacent chunks | No | `75` |
| `RAG_CHUNK_MIN_TOKENS` / `RAG_CHUNK_MAX_TOKENS` | Minimum and maximum chunk bounds | No | `80` / `900` |
| `OLLAMA_BASE_URL` | Local Ollama HTTP endpoint | Yes | `http://127.0.0.1:11434` |
| `OLLAMA_TIMEOUT_SECONDS` | Ollama embedding HTTP timeout | No | `60` |
| `EMBEDDING_MODEL` | Ollama embedding model (`nomic-embed-text:latest`) | Yes | `nomic-embed-text:latest` |
| `EMBEDDING_DIMENSION` | Expected vector dimension | No | `768` |
| `EMBEDDING_BATCH_SIZE` | Chunks embedded per batch (`1..256`) | No | `32` |
| `EMBEDDING_MAX_RETRIES` / `EMBEDDING_RETRY_BASE_SECONDS` | Retry backoff for transient embedding errors | No | `3` / `0.5` |
| `CHROMA_MODE` | Chroma connection mode (`remote` or `local`) | Yes | `remote` |
| `CHROMA_SERVER_HOST` / `CHROMA_SERVER_PORT` | ChromaDB HTTP host and port | Yes (remote) | `localhost` / `8001` |
| `CHROMA_SERVER_SSL` | Use HTTPS to Chroma server | No | `false` |
| `CHROMA_PERSIST_DIRECTORY` | Local persistence path when `CHROMA_MODE=local` | No | `.chroma` |
| `CHROMA_COLLECTION_NAME` | Target Chroma vector collection | No | `knowflow_chunks` |
| `RAG_DENSE_TOP_K` | Initial dense candidate count from Chroma (`1..200`) | No | `40` |
| `RAG_SIMILARITY_THRESHOLD` | Minimum cosine similarity filter (`0..1`) | No | `0.35` |
| `RAG_MAX_RETRIEVAL_RESULTS` | Max reranked chunks passed to generation (`1..50`) | No | `10` |
| `RAG_MAX_CONTEXT_TOKENS` | Max combined context tokens injected in prompt | No | `6000` |
| `RAG_MAX_QUERY_CHARS` | Maximum query string length | No | `10000` |
| `LLM_MODEL` | Answer & Learning Studio generation model | Yes | `llama3.2:latest` |
| `LLM_TEMPERATURE` | Generation sampling temperature | No | `0.2` |
| `LLM_MAX_OUTPUT_TOKENS` | Base max tokens for generation | No | `800` |
| `LLM_CONTEXT_TOKENS` | Ollama `num_ctx` context window | No | `8192` |
| `LLM_TIMEOUT_SECONDS` | LLM generation timeout in seconds | No | `120` |
| `LLM_PROMPT_VERSION` | Prompt version identifier logged on responses | No | `phase06-v1` |
| `VERIFICATION_MODEL` | Think Mode claim verification model | Yes | `llama3.2:latest` |
| `VERIFICATION_TEMPERATURE` | Verification determinism temperature | No | `0.0` |
| `VERIFICATION_MAX_OUTPUT_TOKENS` | Max verification response tokens | No | `1200` |
| `VERIFICATION_PROMPT_VERSION` | Verification prompt tag stored in metadata | No | `phase07-v1` |

**Secret Management Rules:**
- Root `.env` and `frontend/.env` are excluded via `.gitignore` and **must never** be committed.
- Never copy `SUPABASE_SERVICE_ROLE_KEY` into frontend configuration or browser logs.

---

## 18. API Documentation

Interactive OpenAPI documentation is automatically served at **`http://127.0.0.1:8000/docs`** (Swagger UI). All routes are prefixed with `/api/v1`.

### Complete Endpoint Reference

| Method | Endpoint | Description | Auth |
|---|---|---|---|
| `GET` | `/api/v1/health/live` | Liveness probe | Public |
| `GET` | `/api/v1/health/ready` | Checks Supabase Auth & service-role configuration readiness | Public |
| `GET` | `/api/v1/auth/me` | Returns authenticated `user_id`, `email`, `email_verified` | JWT |
| `POST` | `/api/v1/auth/session/validate` | Validates bearer token and expiration | JWT |
| `GET` | `/api/v1/auth/capabilities` | Probes Ollama & Chroma readiness and returns enabled features | JWT |
| `GET` | `/api/v1/profiles/me` | Fetch student profile | JWT |
| `PATCH` | `/api/v1/profiles/me` | Update student profile fields (`full_name`, etc.) | JWT |
| `GET` | `/api/v1/documents` | Cursor-paginated list of owned documents (optional `?status=ready`) | JWT |
| `POST` | `/api/v1/documents/upload` | Multipart upload + ingest (`file`, optional `title`, `document_id`) | JWT |
| `POST` | `/api/v1/documents/{document_id}/versions` | Upload new version preserving ready prior version on failure | JWT |
| `GET` | `/api/v1/documents/{document_id}` | Fetch document details & version metadata | JWT |
| `POST` | `/api/v1/documents/{document_id}/reprocess` | Re-run extraction, chunking, embedding, and indexing | JWT |
| `DELETE` | `/api/v1/documents/{document_id}` | Soft-delete document & clean vector index safely | JWT |
| `GET` | `/api/v1/conversations` | List user conversations | JWT |
| `POST` | `/api/v1/conversations` | Create conversation scoped to `document_ids` | JWT |
| `GET` | `/api/v1/conversations/{conversation_id}` | Retrieve conversation metadata | JWT |
| `GET` | `/api/v1/conversations/{conversation_id}/messages` | Cursor-paginated message & verification history | JWT |
| `PATCH` | `/api/v1/conversations/{conversation_id}` | Rename, change default mode, or archive conversation | JWT |
| `DELETE` | `/api/v1/conversations/{conversation_id}` | Delete conversation | JWT |
| `POST` | `/api/v1/conversations/{conversation_id}/messages` | Submit chat query (`normal` or `think` mode) | JWT |
| `POST` | `/api/v1/learning/quizzes` | Generate grounded quiz (answer keys excluded from response) | JWT |
| `GET` | `/api/v1/learning/quizzes/{quiz_id}` | Retrieve quiz questions without exposing answers pre-submission | JWT |
| `POST` | `/api/v1/learning/quizzes/{quiz_id}/submit` | Grade quiz server-side & return scores, explanations, citations | JWT |
| `POST` | `/api/v1/learning/quizzes/{quiz_id}/retry` | Generate fresh quiz using stored configuration | JWT |
| `POST` | `/api/v1/learning/mind-maps` | Generate hierarchical Level 0–3 mind map with citations | JWT |
| `GET` | `/api/v1/learning/mind-maps/{mindmap_id}` | Retrieve mind map session (in-memory TTL store) | JWT |
| `POST` | `/api/v1/learning/mind-maps/{mindmap_id}/regenerate` | Regenerate fresh mind map from stored configuration | JWT |
| `POST` | `/api/v1/learning/explanations` | Generate `simple` or `detailed` explanation with citations | JWT |
| `POST` | `/api/v1/learning/flashcards` | Generate grounded Q&A flashcards with citations | JWT |
| `POST` | `/api/v1/learning/practice-questions` | Generate open/short-answer practice questions | JWT |
| `POST` | `/api/v1/learning/practice-questions/{target_id}/submit` | Evaluate user's practice answer against reference evidence | JWT |

### Request & Response Examples

#### 1. Chat Message (`POST /api/v1/conversations/{conversation_id}/messages`)
```json
// Request
{
  "content": "Explain the light-dependent reactions and Calvin cycle.",
  "mode": "think",
  "client_request_id": "6f7b9a22-3d1e-4c6c-9d4e-1b1b9d2e8f10"
}
```
```json
// Response (abbreviated from ChatResponse)
{
  "conversation_id": "2c8d...",
  "assistant_message": {
    "id": "9a1f...",
    "role": "assistant",
    "mode": "think",
    "content": "The light-dependent reactions occur in thylakoids to produce ATP and NADPH [E1]...",
    "citations": [
      {
        "evidence_id": "E1",
        "document_title": "Biology_Cellular_Energetics.pdf",
        "source_location": { "type": "pdf_page", "page_start": 1, "page_end": 1, "display": "Page 1" },
        "excerpt": "Photosynthesis converts light energy into chemical energy..."
      }
    ],
    "verification": {
      "status": "VERIFIED",
      "claims": [
        {
          "claim_id": "C1",
          "claim_text": "Light-dependent reactions take place in thylakoids.",
          "classification": "SUPPORTED",
          "evidence_ids": ["E1"]
        }
      ]
    }
  }
}
```

#### 2. Generate Mind Map (`POST /api/v1/learning/mind-maps`)
```json
// Request
{
  "document_id": "4e12...",
  "document_ids": ["4e12..."],
  "root_topic": "Cellular Energetics",
  "scope": "topic",
  "detail_level": "standard"
}
```
```json
// Response (abbreviated from MindMapResponse)
{
  "id": "fd684a12-26d7-4b71-a032-bbc5e84feddf",
  "title": "Cellular Energetics",
  "detail_level": "standard",
  "scope": "topic",
  "central_node": { "id": "n1", "label": "Cellular Energetics", "level": 0, "is_central": true, "parent_id": null, "evidence_ids": ["E1"] },
  "nodes": [
    { "id": "n1", "label": "Cellular Energetics", "level": 0, "parent_id": null, "children_ids": ["n2"], "citations": [] }
  ],
  "edges": [
    { "id": "edge_1", "source": "n1", "target": "n2", "relationship": "core component", "relationship_type": "PART_OF" }
  ]
}
```

---

## 19. Testing and Quality Assurance

### Automated Test Suites & Observed Results

| Suite | Scope & Mock Status | Observed Result |
|---|---|---|
| **Backend Unit & Regression Suite** (`backend/tests/unit/`) | Mocked Supabase HTTP, mocked Ollama/Chroma where deterministic: chat orchestration, RAG retrieval & rerank, citation mapping, verification, ingestion, SQL migration & RLS checks, Quiz/Mind Map/Learning Studio API & service logic | **151 passed in 11.33s** (`python -m pytest tests/unit -v`) |
| **Frontend Production Build** (`cd frontend && npm run build`) | Full TypeScript compilation (`tsc -b`) and Vite production bundle | **Passed (`✓ built in 5.39s`)** |
| **Frontend Vitest Suites** (`tests/Logo.test.tsx`, `validation`, `profileApi`, `MyDocumentsPage`, `AuthFlow`, `learningStudioService`, `LearningStudio`, `ChatPage`) | Mocked API services & Supabase client under `jsdom` | **8 / 9 files (43 tests) passed**; `tests/ProtectedRoute.test.tsx` triggered a Vitest worker OOM/hang when running the unauthenticated `<Navigate>` test without a matching `/sign-in` route inside `MemoryRouter` during full-suite `npm run test`. |

### Manual & Live-Service Validation
- Live local evaluations verified document ingestion (`PDF`/`DOCX`/`PPTX`), real `nomic-embed-text:latest` embeddings, real WSL ChromaDB (`:8001`), live `llama3.2:latest` chat (Normal Mode + Think Mode), live Quiz generation/scoring, and live Mind Map generation (`topic` standard, `document_wide` detailed, `regenerate`, and `INSUFFICIENT_EVIDENCE` off-topic abstention).

### Exact Test Commands
```powershell
# Backend unit tests (all 151 deterministic unit tests)
cd backend
python -m pytest tests/unit -v

# Backend targeted RAG & Learning Studio checks
python -m pytest tests/unit/retrieval tests/unit/generation tests/unit/verification tests/unit/chat tests/unit/learning -v

# Frontend TypeScript & Vite production build
cd frontend
npx tsc --noEmit
npm run build

# Frontend verified Vitest suites
npx vitest run tests/Logo.test.tsx tests/learningStudio tests/chat tests/auth/AuthFlow.test.tsx tests/documents/MyDocumentsPage.test.tsx tests/profileApi.test.ts tests/validation.test.ts
```

*(Note: `backend/tests/integration/` tests marked `@pytest.mark.ollama` and `@pytest.mark.chroma` require live local Ollama and ChromaDB services running.)*

---

## 20. Security and Privacy

- **JWT Verification:** All protected API endpoints validate Supabase-issued JWTs against configured `SUPABASE_JWT_ISSUER`, `SUPABASE_JWT_AUDIENCE`, and `SUPABASE_JWKS_URL` (`backend/app/auth/jwt.py`). The local dev harness fails closed whenever `API_ENVIRONMENT != "development"`.
- **PostgreSQL Row Level Security (RLS):** Every table across `profiles`, `documents`, `document_versions`, `document_chunks`, `conversations`, `messages`, `message_claims`, `message_citations`, and `learning_quizzes` restricts `authenticated` queries strictly to owner records.
- **Private Storage Scoping:** Uploaded files live in a private (`public = false`) `documents` bucket constrained to `{auth.uid()}/{document_id}/{version_id}/{filename}`.
- **Canonical Chunk Authorization:** Vector results returned from ChromaDB are treated as unverified pointers and verified against PostgreSQL ownership, non-deleted state, and version status before entering LLM prompts.
- **Prompt Injection Defense:** Retrieved text chunks are isolated inside structured data blocks (`VALIDATED_EVIDENCE_JSON`) with explicit system instructions treating document content as untrusted data.
- **Server-Side Answer-Key Isolation:** Quiz correct options and explanations remain on the backend (`SELECT` blocked from `anon`/`authenticated` in Phase 09 SQL and excluded from `QuizSessionResponse`) until quiz submission.
- **Strict Secret Hygiene:** `.env` credentials (`SUPABASE_SERVICE_ROLE_KEY`) remain strictly server-side and ignored in `.gitignore`.

---

## 21. Limitations and Known Issues

1. **Pending Remote Phase 09 Migration & Mind Map In-Memory Sessions:** `202612140001_phase09_learning_studio.sql` is created in the repo but has not been applied to remote Supabase yet; Learning Studio currently supports session storage via an in-memory backend store (2-hour TTL, lost on FastAPI restart). Mind Map sessions do not yet have dedicated SQL tables.
2. **Learning Analytics Deferred (Phase 10):** `/app/analytics` displays live ready-document and conversation totals, while quiz/mastery analytics (`Unavailable`) await future `/api/v1/analytics/*` backend endpoints.
3. **Full Frontend Vitest `ProtectedRoute.test.tsx` Hang:** Running `npm run test` unfiltered hangs/OOMs in `jsdom` on `tests/ProtectedRoute.test.tsx` (`<Navigate to="/sign-in">` inside `<MemoryRouter>` without a target `/sign-in` route), although the other 8 test files (43 tests) pass.
4. **Windows Host Binary Constraints:** On Windows hosts with strict Application Control policies, native `chromadb` and Rollup binaries are blocked; running ChromaDB (and optionally Vite) inside WSL Ubuntu (`CHROMA_MODE=remote`) avoids disabling OS security protections.
5. **Local 3B LLM Inference Constraints:** `llama3.2:latest` latency (30s+ per multi-step generation/verification turn on CPU) and occasional structured-JSON schema drift require backend retry loops and strict output validators.
6. **Non-OCR / Scanned PDF Limitation:** `PyMuPDF` extracts embedded text from PDFs cleanly, but image-only scanned PDFs without embedded text require external OCR before yielding chunks.

---

## 22. Performance and Resource Requirements

No synthetic accuracy benchmarks or speed claims are fabricated here; observed runtime behavior depends on the following verified architectural factors:

- **Chunking & Embedding Cost:** Large documents up to `200` pages split into `450`-token windows are batched (`EMBEDDING_BATCH_SIZE=32`) into `nomic-embed-text:latest`, scaling linearly with chunk count.
- **Hybrid Retrieval Budget:** Each query fetches `RAG_DENSE_TOP_K=40` candidates (expanded slightly for multi-document queries), runs PostgreSQL validation in one batch query, and caps generation prompts at `RAG_MAX_RETRIEVAL_RESULTS=10` and `RAG_MAX_CONTEXT_TOKENS=6000`.
- **Think Mode Multiplier:** Think Mode verifies multi-claim answers with independent verification calls per claim (`temperature=0.0`) after generation, increasing end-to-end latency proportionally to claim count (`3–5` claims).
- **Hardware Impact:** Running `llama3.2:latest` on a CUDA/Metal GPU keeps structured JSON chat, Mind Map, and Quiz generation responsive; CPU-only machines require generous `LLM_TIMEOUT_SECONDS` (default `120s`).
- **Upload Storage Limit:** Bounded to `25 MiB` (`26,214,400` bytes) per document version across PostgreSQL, FastAPI upload buffering, and Supabase Storage.

---

## 23. Future Enhancements *(Planned — Not Yet Implemented)*

- **Phase 10 Learning Analytics Backend:** Persistent quiz score history, weak-topic tracking, and study streak APIs (`/api/v1/analytics/*`).
- **Persistent Learning Studio Database Migration:** Apply Phase 09 quiz/practice tables cleanly and add dedicated SQL tables for saved Mind Maps and Flashcard decks.
- **OCR Support for Scanned PDFs:** Pre-extraction OCR fallback when embedded PDF text length is near zero.
- **Streaming Server Responses (SSE):** Token-by-token streaming for chat and explanation answers alongside structured citation verification.
- **Agentic Study Workflows:** Multi-step personalized study planners and spaced-repetition flashcard scheduling.
- **Multilingual & Voice Learning:** Multilingual document cross-querying and voice-based study interaction.

---

## 24. Contributing Guidelines

1. **Fork the repository** on GitHub and create a feature branch:
   ```bash
   git checkout -b feat/your-feature-name
   ```
2. **Never commit secrets** (`.env`, `frontend/.env`, service-role keys, or personal test files).
3. **Run verification before committing:**
   ```powershell
   cd backend && python -m pytest tests/unit -v
   cd ../frontend && npx tsc --noEmit && npm run build
   ```
4. **Commit with clear Conventional Commit messages** and open a Pull Request against `main`:
   ```bash
   git add <files>
   git commit -m "feat: describe your change concisely"
   git push origin feat/your-feature-name
   ```

---

## 25. Roadmap

### Completed
- [x] Supabase Authentication (Email/Password, Google OAuth, Password Reset, JWKS verification)
- [x] Private Document Upload, Versioning & Extraction (`PDF`, `DOCX`, `PPTX`)
- [x] Ollama Nomic Embeddings + Remote ChromaDB + Canonical PostgreSQL Validation
- [x] Hybrid Semantic + Lexical Reranking & Subject-Independent RAG
- [x] Redesigned Chat Workspace (Normal Mode, Think Mode Verification Panel, Evidence Drawer, History)
- [x] Official KnowFlow AI SVG Branding & Favicon
- [x] Learning Studio Backend & UI (Quiz Generator, Mind Map Generator, AI Explanations, Flashcards, Practice Questions)

### In Progress / Pending Integration
- [ ] Apply Phase 09 SQL migration (`202612140001_phase09_learning_studio.sql`) and add Mind Map persistence schema
- [ ] Fix `frontend/tests/ProtectedRoute.test.tsx` MemoryRouter `<Routes>` wrapper for clean `npm run test` exit
- [ ] Populate screenshot assets in `docs/images/`

### Planned
- [ ] Phase 10 Learning Analytics Backend (`/api/v1/analytics/*`)
- [ ] OCR pipeline for image-scanned academic PDFs
- [ ] Streaming response delivery & spaced-repetition scheduling

---

## 26. License

No `LICENSE` file currently exists in the repository; an open-source license has not yet been selected.

---

## 27. Author and Contact

- **Developer:** TAMIL R
- **GitHub Profile:** [https://github.com/Tamil-Ramamoorthi](https://github.com/Tamil-Ramamoorthi)
- **Project Repository:** [https://github.com/Tamil-Ramamoorthi/KnowFlow_AI](https://github.com/Tamil-Ramamoorthi/KnowFlow_AI)
- **Demo Video:** [https://lnkd.in/p/dUW_i-By](https://lnkd.in/p/dUW_i-By)
