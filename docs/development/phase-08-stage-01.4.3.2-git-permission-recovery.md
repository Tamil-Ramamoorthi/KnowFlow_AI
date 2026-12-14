# Phase 08 Stage 01.4.3.2: Git Permission Recovery

## Approval status

**PERMISSION CHANGE NOT APPLIED — WAITING FOR PROJECT-OWNER APPROVAL**

This stage performed read-only diagnosis only. No ACL, project file, Git
metadata, application code, migration, commit, or remote repository was
modified.

## Root cause

Git staging fails because the `.git` metadata directory has explicit deny ACL
entries that block the write operations Git needs for its index lock and object
database. The project root itself is writable.

The failure is not caused by a stale lock file or a concurrent Git process:

- `.git\index` does not exist;
- `.git\index.lock` does not exist;
- no `git`, `git-remote-https`, or `git-lfs` process is running;
- `git add -A` fails while creating `.git\index.lock`;
- a custom-index probe fails while writing an object into `.git\objects`.

## 1. Exact ACL entries

The current user is:

```text
User: tamil\tamil
SID:  S-1-5-21-1245576344-1386300749-3014368173-1001
```

The two deny principals are unresolved local/domain SIDs:

```text
S-1-5-21-2746621839-1239783217-495935966-2372829091
S-1-5-21-1614517434-3546037233-2624476154-2083473609
```

Their explicit deny entries on `.git` are equivalent to:

```text
AccessControlType: Deny
Rights: DeleteSubdirectoriesAndFiles, Write, Delete, ReadPermissions, Synchronize
Inheritance: None
Propagation: None
```

Each SID also has an explicit inherited-only deny ACE on `.git` with object and
container inheritance. The same deny rights are inherited by `.git\objects`
and `.git\refs`, where Git must create loose objects and update refs.

The same two SIDs have Allow Modify entries on the project root, but the more
specific `.git` deny entries take precedence for Git metadata writes. Windows
SID translation could not resolve either SID to a named local/domain account.

## 2. Affected directories and ownership

| Path | Owner | Relevant ACL result |
|---|---|---|
| `C:\PROJECT\KnowFlow-AI` | `TAMIL\tamil` | Modify available; ordinary project writes work |
| `C:\PROJECT\KnowFlow-AI\.git` | `TAMIL\tamil` | Explicit deny ACEs for both unresolved SIDs |
| `.git\objects` | `TAMIL\tamil` | Inherited deny ACEs block object creation |
| `.git\refs` | `TAMIL\tamil` | Inherited deny ACEs block ref updates |
| `.git\config` | `TAMIL\tamil` | Same deny principals; readable but not safely writable by Git |
| `.git\index` | absent | Not created because staging has never succeeded |
| `.git\index.lock` | absent | Not created; no lock contention exists |

The project root and `.git` are both owned by the interactive user, but the
managed deny ACEs still prevent the Git process from writing under `.git`.

## 3. Organizational/security policy indicators

- The current shell is medium integrity; Administrators are deny-only and the
  shell is not elevated.
- `gpresult /r /scope user` returns Access Denied, so effective Group Policy
  cannot be inspected from this token.
- `Get-CimInstance Win32_ComputerSystem` is also access denied, so domain
  membership could not be independently read.
- The unresolved SIDs and explicit `.git` deny ACLs are consistent with a
  managed workspace/sandbox policy, but the responsible policy object cannot
  be identified from the current token.
- No Windows security feature was disabled or bypassed.

## 4. Minimum permission required by Git

For staging and later local commit operations, the Git process identity needs
Modify-equivalent access limited to the Git metadata tree, including:

- read/list/traverse of `.git` and descendants;
- create and write `.git\index.lock`, `.git\index`, and `.git\config`;
- create/write/delete loose and packed objects under `.git\objects`;
- create/write/delete refs and reflogs under `.git\refs` and `.git\logs`;
- delete temporary lock files created by Git;
- Synchronize.

Full Control over the whole project is not required. Write access to source
directories is unrelated to the staging failure.

## 5. Proposed safe correction

Do not change permissions yet. The project owner/environment owner should first
identify which managed security principal is applied to the Git process.

Then approve one narrow option:

1. Preferred: run the repository in an approved Git-enabled workspace where
   the actual Git process identity has Modify access to `.git` metadata and is
   not subject to the managed deny ACEs.
2. If this workspace must be retained: apply a narrowly scoped ACL exception
   to `.git` only for the actual Git process identity, granting Modify-equivalent
   rights to the metadata paths required above. Review the two unresolved deny
   SIDs first; remove or replace only those specific `.git` deny ACEs if the
   environment owner confirms they are the sandbox restriction causing the
   failure. Do not reset ACLs recursively on the project and do not touch
   unrelated deny entries.

The exact permission change requested is:

```text
Target:    C:\PROJECT\KnowFlow-AI\.git and required Git metadata descendants
Principal: the verified Git process identity
Grant:     Modify-equivalent Git metadata access
Scope:     Git metadata only; no project-wide permission change
```

An administrator/environment-owner approval is required because the current
token cannot inspect effective policy and any ACL modification affects a
security boundary. No `icacls /grant`, deny removal, elevation, or recursive
ACL command was run.

## 6. Security implications

Granting Git metadata Modify access allows the principal to alter repository
history, refs, hooks, and index state. It must therefore be limited to the
verified project owner/Git process identity and the `.git` tree. Granting broad
Full Control, changing the project root ACL, removing all deny ACEs, or
disabling Application Control would exceed the minimum required scope and is
not recommended.

## Recovery results

| Check | Result |
|---|---|
| Current user/SID identified | **PASSED** |
| Project root ACL inspected | **PASSED** |
| `.git`/objects/refs ACL inspected | **PASSED** |
| Deny SIDs resolved to account names | **BLOCKED** — unresolved from current token |
| Policy ownership identified | **BLOCKED** — Group Policy/CIM access denied |
| Git process contention | **PASSED** — no Git process or lock file |
| Permission change applied | **NOT APPLIED** — approval required |
| Git write test after recovery | **NOT RUN** — no recovery applied |

## Files modified

Only this report was created:

```text
docs/development/phase-08-stage-01.4.3.2-git-permission-recovery.md
```

No application code, SQL migration, `.git` metadata, ACL, commit, or remote
repository was modified.

## Final status

**WAITING FOR PROJECT-OWNER APPROVAL**

After approval, apply only the approved narrow ACL correction, verify
`git status`, stage a harmless temporary test file, remove that file safely,
and stop without committing or pushing.
