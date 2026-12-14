# Phase 02 — Authentication & Student Management

## Scope

Implemented:

- Supabase email/password registration and login.
- Google OAuth redirect flow.
- Email verification and resend.
- Forgot-password and reset-password flows.
- Persistent session restoration and secure sign-out.
- Protected frontend routes.
- FastAPI Supabase JWT verification through JWKS.
- Authenticated `/auth` endpoints.
- Student profile read/update experience.
- Profiles table, trigger, timestamps, constraints, and RLS.

Document upload, RAG, embeddings, ChromaDB, and document processing are not part of this phase.

## Supabase configuration

Create separate development and production Supabase projects.

In Supabase Auth settings:

1. Enable Email provider.
2. Configure email confirmation according to the target environment.
3. Enable Google provider.
4. Add the Google OAuth client ID and secret in the Supabase dashboard only.
5. Add the local redirect URL:

```text
http://localhost:5173/auth/callback
```

6. Add the deployed frontend callback URL before production use.
7. Set the project Site URL to the matching frontend origin.

Google OAuth client secrets are never placed in this repository or frontend environment variables.

## Database migration

Apply the Phase 02 migration through the Supabase migration workflow after reviewing the target project:

```text
supabase/migrations/202612130001_phase02_profiles.sql
```

The migration creates only `public.profiles`, its timestamp/user trigger, and profile RLS policies. It does not reset the database or modify unrelated tables.

## Environment variables

Copy `.env.example` into environment-specific files. Do not commit those files.

Frontend:

```text
VITE_SUPABASE_URL
VITE_SUPABASE_ANON_KEY
VITE_API_URL
VITE_AUTH_REDIRECT_URL
```

Backend:

```text
SUPABASE_URL
SUPABASE_ANON_KEY
SUPABASE_JWT_ISSUER
SUPABASE_JWKS_URL
SUPABASE_JWT_AUDIENCE
API_CORS_ORIGINS
API_ENVIRONMENT
API_REQUEST_TIMEOUT_SECONDS
```

The frontend anon key is intended for Supabase client use. The service-role key is not required by the Phase 02 implementation and must not be exposed.

## Local development

Frontend:

```powershell
cd frontend
npm install
npm run dev
```

Backend:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[test]"
uvicorn app.main:app --reload --port 8000
```

The frontend expects `http://localhost:8000/api/v1` by default. The backend expects the frontend at `http://localhost:5173` by default.

## Testing

Frontend:

```powershell
cd frontend
npm test
npm run build
```

Backend:

```powershell
cd backend
python -m pytest
```

Tests cover validation, protected-route behavior, JWT issuer/audience/expiry validation, public health access, and missing-token rejection. Full live OAuth, email delivery, and Supabase RLS tests require configured Supabase project credentials and are not claimed as executed without those credentials.

## Security notes

- Passwords are handled only by Supabase Auth and are never stored by KnowFlow.
- Browser session persistence stores session tokens through the Supabase client storage adapter; it never stores passwords.
- FastAPI validates bearer tokens independently of frontend route guards.
- Profile identity comes from the JWT subject, not request payload data.
- The backend uses caller-scoped Supabase REST requests for profile reads/updates.
- Profile email is read-only and comes from the validated JWT.

## Known limitations

- Google provider dashboard configuration remains a manual step.
- Email delivery and templates are controlled by Supabase.
- Profile image upload is not implemented; Phase 02 accepts an optional HTTPS image URL.
- Full production rate limiting requires deployment infrastructure; endpoint-level limits remain a deployment concern.
- Live Supabase integration tests require a safe test project and credentials.

