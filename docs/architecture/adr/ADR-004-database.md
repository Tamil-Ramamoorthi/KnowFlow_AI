# ADR-004: Supabase PostgreSQL as Canonical Database

## Context

KnowFlow AI requires relational ownership, document versions, processing state, message history, citations, quizzes, and analytics.

## Decision

Use Supabase PostgreSQL as the canonical database. Store chunk text, generic source locations, claim/citation mappings, processing state, and a PostgreSQL full-text search vector in PostgreSQL. Logical documents point to a nullable `current_version_id` with a deferred same-document foreign-key validation; conversations and quizzes pin explicit document versions.

## Alternatives

- SQLite: useful locally but insufficient as the shared hosted system of record.
- Separate managed PostgreSQL provider: duplicates infrastructure already supplied by Supabase.
- Store all metadata in Chroma: weak relational integrity, ownership, and analytics support.

## Advantages

- Foreign keys and transactional state.
- RLS and Supabase Auth integration.
- Full-text search for hybrid retrieval.
- Strong analytics and auditability.

## Disadvantages

- Hosted limits and provider dependency.
- Direct service-role database access requires extra care around RLS expectations.

## Consequences

Repositories must make ownership explicit. Chroma is treated as a derived index. Answer keys live in a private table/schema rather than the student-visible question table. Soft deletion is the application behavior; hard purge is a trusted ordered workflow. New tables or policy changes require reviewed migrations after Phase 01.
