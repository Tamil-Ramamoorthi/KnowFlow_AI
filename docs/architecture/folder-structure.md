# KnowFlow AI Folder Structure

## Repository tree

```text
KNOWFLOW-AI/
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── app/
│   │   ├── routes/
│   │   ├── components/{common,layout,ui}/
│   │   ├── features/{auth,dashboard,documents,chat,evidence,think-mode,learning,analytics,profile}/
│   │   ├── hooks/
│   │   ├── lib/
│   │   ├── store/
│   │   ├── types/
│   │   └── styles/
│   ├── tests/
│   └── package.json, vite.config.ts, tsconfig.json
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── config/
│   │   ├── api/v1/
│   │   ├── auth/
│   │   ├── documents/
│   │   ├── ingestion/
│   │   ├── embeddings/
│   │   ├── retrieval/
│   │   ├── generation/
│   │   ├── verification/
│   │   ├── conversations/
│   │   ├── learning/
│   │   ├── analytics/
│   │   ├── repositories/
│   │   ├── integrations/{supabase,chroma,ollama}/
│   │   ├── schemas/
│   │   ├── middleware/
│   │   └── exceptions/
│   ├── worker/{runner.py,job_handlers,locking.py}
│   ├── tests/{unit,integration,contract,fixtures}
│   └── pyproject.toml
├── shared/{api-contracts,types}/
├── supabase/{migrations,seed,policies}/
├── evaluation/{datasets,golden_answers,retrieval_cases,reports}/
├── infra/{docker,deployment,monitoring}/
├── docs/{architecture,api,evaluation,operations,development,adr}/
├── scripts/{setup,development,maintenance}/
├── README.md
├── .gitignore
├── .editorconfig
└── .env.example
```

## Directory responsibilities

| Directory | Purpose | Expected files | Must not contain |
|---|---|---|---|
| `frontend/src/app` | App bootstrap and providers | Router, session provider, query provider | Feature business logic |
| `frontend/src/routes` | Route-level composition and guards | Protected route definitions, page shells | Database calls duplicated from features |
| `frontend/src/components/common` | Reusable domain-neutral components | Loading, errors, empty states | Feature-specific data fetching |
| `frontend/src/components/layout` | App shell and navigation | Header, sidebar, page layout | RAG or database logic |
| `frontend/src/components/ui` | Design-system primitives | Buttons, dialogs, inputs, badges | API clients and feature rules |
| `frontend/src/features` | Feature-based UI and hooks | Auth, documents, chat, learning modules | Cross-feature utility duplication |
| `frontend/src/hooks` | Shared React hooks | Session, debounce, pagination hooks | Server-side business rules |
| `frontend/src/lib` | Frontend integrations | API client, Supabase client, formatters | Page-specific UI |
| `frontend/src/store` | Small client-only state | UI preferences, temporary selections | Server cache that belongs in query state |
| `frontend/src/types` | Frontend-only types | UI models and generated API types | Secret configuration |
| `frontend/tests` | Frontend tests | Unit, component, integration fixtures | Backend test code |
| `backend/app/api/v1` | HTTP routing and dependency wiring | Routers, request parsing, response mapping | Domain algorithms or direct model calls |
| `backend/app/auth` | Request identity and authorization | JWT validation, current-user context | OAuth provider secrets |
| `backend/app/documents` | Document domain services | Lifecycle, version, ownership rules | PyMuPDF implementation details |
| `backend/app/ingestion` | Extraction and chunking | Parsers, cleaners, chunker | HTTP route definitions |
| `backend/app/embeddings` | Embedding application service | Batch policy, dimension checks | Chroma connection details |
| `backend/app/retrieval` | Search and context selection | Dense, lexical, RRF, reranking | UI rendering |
| `backend/app/generation` | Prompt and model orchestration | Normal/Think Mode generation | Raw HTTP routes |
| `backend/app/verification` | Evidence validation | Claim checking, citation validation | User profile logic |
| `backend/app/conversations` | Conversation domain | Message lifecycle and persistence | Model-specific HTTP clients |
| `backend/app/learning` | Quiz, mind map, recommendation domain | Generation and grading services | React Flow components |
| `backend/app/analytics` | Read-only aggregations | Topic and progress queries | Raw model prompts |
| `backend/app/repositories` | Persistence abstraction | PostgreSQL/Supabase repository implementations | Prompt templates |
| `backend/app/integrations` | External adapters | Supabase, Chroma, Ollama clients | Product policy decisions |
| `backend/app/schemas` | Pydantic contracts | API, generation, verification models | SQL migration files |
| `backend/app/middleware` | Cross-cutting HTTP behavior | Auth, rate limit, request ID, exception mapping | Feature workflows |
| `backend/worker` | Background execution | Queue runner, job handlers, locking | Public HTTP endpoints |
| `backend/tests` | Backend tests | Unit, integration, contract, fixtures | Production modules |
| `shared/api-contracts` | Cross-language contract reference | OpenAPI snapshots or schema documentation | Runtime implementations |
| `shared/types` | Shared generated/manual types | Stable enums and wire types | Database credentials |
| `supabase` | Database lifecycle | Migrations, seed data, RLS policy source | Application code |
| `evaluation` | Retrieval and answer evaluation | Datasets, labels, reports | Production user data |
| `infra` | Deployment and operations | Container/deployment/monitoring descriptors | Business logic |
| `docs` | Architecture and process documentation | ADRs, contracts, runbooks | Temporary notes or secrets |
| `scripts` | Safe repeatable developer tasks | Setup, local development, maintenance helpers | Destructive unscoped cleanup |

## Dependency direction

```text
API -> domain services -> repositories/integrations
Worker -> domain services -> repositories/integrations
Schemas may be used by API and domain services
Repositories must not import API routers
Integrations must not define product policy
Frontend features may use frontend lib clients, not backend internals
```

## Refinements

- `conversation_documents`, `quiz_session_documents`, and citation join structures are required for normalized multi-document scope.
- `shared/api-contracts` is a contract/documentation boundary; it is not a second source of backend business logic.
- `frontend/store` is intentionally limited so it does not become a second server cache.
- Background job code is separate from API routing but reuses application services.

