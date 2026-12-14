# Phase 08 Stage 01.4.1: Validation Environment Recovery

## Result

Validation environment recovery is **incomplete**. The Stage 01.4 source
controls can be independently reviewed again only after a real Git checkout,
an isolated PostgreSQL validation environment, and working test-process
permissions are provided.

No application code, migration, or test source was modified. No Git repository
was initialized. No migration was applied, and no Supabase remote database was
contacted or changed. Stage 02 was not started.

## 1. Git repository

### Investigation

- The active project root is `C:\PROJECT\KnowFlow-AI`, identified by the
  KnowFlow backend, frontend, Supabase migrations, and development documents.
- No `.git` directory exists in `C:\PROJECT\KnowFlow-AI`.
- No `.git` directory exists anywhere under `C:\PROJECT` for this project.
- Other unrelated repositories exist elsewhere under `C:\PROJECT`, confirming
  Git itself is installed and discoverable but not attached to KnowFlow AI.
- `git -C C:\PROJECT\KnowFlow-AI rev-parse --show-toplevel` fails with
  “not a git repository.”

### Root cause

The KnowFlow AI directory is an exported/untracked working copy rather than a
Git checkout, or its `.git` metadata was omitted from the workspace. The prior
review correctly could not inspect an actual diff.

### Recovery

No recovery was performed because initializing a repository or reconstructing
history would require project-owner approval and could misrepresent the change
set.

### Status

Actual diff inspection and `git diff --check` remain unavailable. A project
owner must provide the real checkout or the exact Stage 01.4 diff.

## 2. PostgreSQL

### Investigation

- `psql`, `pg_isready`, `postgres`, and `initdb` are unavailable.
- No PostgreSQL Windows service was found.
- No process was listening on local port 5432.
- Docker CLI is installed, but `docker info` reports that the Docker Desktop
  Linux engine pipe is missing; the Docker daemon is not running.
- The Supabase CLI is installed, but even its local invocation is blocked by
  an `EPERM` while attempting to write its user telemetry temporary file.
  No Supabase command was used to push, reset, apply, or inspect a database.

### Root cause

There is no available local PostgreSQL server or usable local Supabase/Docker
stack. Installing software or starting/modifying services was outside the
authorized scope.

### Status

An isolated local validation database cannot be used in this environment.
Migration execution, PostgreSQL privilege checks, RLS role tests, and trigger
acceptance/rejection tests remain pending.

## 3. Chroma and pytest temporary directories

### Investigation

The three affected tests are:

- `test_chroma_indexing_preserves_metadata_and_filters_by_document`;
- `test_duplicate_indexing_is_idempotent`;
- `test_reindex_removes_stale_chunks_and_delete_removes_document`.

They fail during pytest `tmp_path` setup with Windows `WinError 5` while
scanning `C:\Users\tamil\AppData\Local\Temp\pytest-of-tamil`. No test
assertion is reached.

A project-local directory was created and a direct Python write/read probe
passed. Running the affected tests with:

```text
--basetemp C:\PROJECT\KnowFlow-AI\.validation-tmp-stage0141
```

still produced `EEE..`; pytest then failed while cleaning up the same
project-local base directory with `WinError 5`. ACL inspection itself is also
denied. No ACLs or Windows security settings were weakened.

### Root cause

The managed Windows execution environment permits direct project-local file
access but denies pytest's directory enumeration/cleanup operations for its
generated temporary directories. This is a process/filesystem ACL or sandbox
policy issue, not a Chroma assertion failure or missing dependency.

### Recovery status

Not recovered. The two temporary directories created for this investigation
could not be removed because the same ACL restriction denied recursive access.
They are confined to the project workspace and contain no application or
secret data.

## 4. Frontend Vitest and esbuild

### Investigation

- Node: `v24.14.0` from `C:\Program Files\nodejs\node.exe`.
- npm: `11.9.0`.
- `frontend\node_modules` exists and `npm ls --depth=0` reports the declared
  frontend dependencies installed.
- esbuild package version: `0.28.2`.
- The native `@esbuild\win32-x64\esbuild.exe` exists and runs directly,
  returning version `0.28.2`.
- Node can load the esbuild package, but an esbuild transform fails when the
  package tries to spawn its service: `Error: spawn EPERM`.
- `npm test -- --run` fails during Vitest config loading for the same reason.

### Root cause

The native dependency is present and executable; Windows denies the child
process spawn initiated by Node. This is an execution-policy/sandbox or
application-control restriction, not a missing or corrupt npm installation.

### Recovery status

Not recovered. No dependency reinstall, security bypass, or policy change was
attempted.

## Test results

Passed:

- Backend unit suite excluding the three blocked Chroma temp-fixture tests:
  `64 passed`.
- Focused Stage 01.4 correction suite: `25 passed`.
- `python -m compileall -q app`.

Blocked:

- Three Chroma indexing tests: `EEE` during pytest temporary-directory setup;
  two non-temp tests in the file passed.
- Frontend Vitest: startup `spawn EPERM` from esbuild.
- `git diff --check`: unavailable because the project is not a Git working
  tree.
- PostgreSQL migration execution and database behavior tests: unavailable
  because no local database/server is available.

## Remaining limitations

The prior Stage 01.4 independent review remains evidence-limited:

- the exact Git change set cannot be authenticated;
- SQL syntax, grants, RLS behavior, and trigger behavior have not run against
  PostgreSQL;
- the affected Chroma tests cannot complete under the current ACL policy;
- frontend regression tests cannot start under the current Node child-process
  policy.

## Re-review readiness

**NOT READY FOR INDEPENDENT RE-REVIEW YET**

Provide the original KnowFlow Git checkout or exact diff, an approved isolated
PostgreSQL/Supabase validation environment, and a Windows test context that
permits pytest temporary-directory operations and Node child-process spawning.
Project-owner approval is required before any system-service, dependency, Git
metadata, migration, or remote-database action.
