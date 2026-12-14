# ADR-001: React/Vite Frontend

## Context

KnowFlow AI needs a typed, interactive browser application with protected routes, streaming chat, evidence panels, quiz workflows, analytics, and React Flow mind maps.

## Decision

Use React with TypeScript, Vite, and Tailwind CSS. Organize the UI by feature.

## Alternatives

- Next.js: unnecessary server-rendering and routing complexity for the approved separate FastAPI backend.
- Plain JavaScript: weaker contracts for streaming events and evidence data.
- Vue or Angular: valid alternatives, but not aligned with the approved team/tooling direction.

## Advantages

- Strong component ecosystem.
- Type safety for API and event contracts.
- Fast local development.
- Straightforward static deployment.
- Direct compatibility with React Flow.

## Disadvantages

- Client-side session and route handling must be designed carefully.
- SPA deployments need correct fallback routing.

## Consequences

The frontend remains a separate application. Server state and API interactions are centralized in frontend libraries/features; UI components must not contain backend business logic.

