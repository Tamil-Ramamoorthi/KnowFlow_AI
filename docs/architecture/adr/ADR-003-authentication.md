# ADR-003: Supabase Auth with Google OAuth

## Context

Students need secure Google login, sessions, identity claims, and PostgreSQL RLS integration without building a custom identity service.

## Decision

Use Supabase Auth with Google OAuth. FastAPI validates Supabase-issued JWTs and uses the subject as the application user ID.

## Alternatives

- Custom OAuth implementation: unacceptable security and maintenance burden.
- Auth0 or Clerk: viable but introduces another platform beyond the approved Supabase stack.
- Google OAuth directly in FastAPI: duplicates session and refresh responsibilities.

## Advantages

- Managed OAuth callback and session lifecycle.
- Direct identity integration with Supabase policies.
- Lower implementation and operational burden.

## Disadvantages

- Provider configuration is environment-sensitive.
- Migration away from Supabase Auth would require identity mapping.
- Free-tier quotas and provider policy changes remain external dependencies.

## Consequences

The browser must never receive a service-role key. Development and production use separate redirect configurations and Supabase projects.

