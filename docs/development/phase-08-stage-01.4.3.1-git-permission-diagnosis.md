# Phase 08 Stage 01.4.3.1: Git Permission Diagnosis

## Final status

**BLOCKED — PROJECT-OWNER / ENVIRONMENT-OWNER PERMISSION ACTION REQUIRED**

Git cannot stage files because writes to the `.git` metadata directory are
explicitly denied by the managed Windows filesystem context. No permission was
changed, `.git` was not deleted, and no Git operation was forced.

## Root cause

The project root is writable, but the newly initialized `.git` directory and
its important descendants have explicit deny ACL entries for two managed
security identities:

```text
S-1-5-21-2746621839-3546037233-2624476154-2372829091
S-1-5-21-1614517434-3546037233-2624476154-2083473609
```

The denies cover write/delete and related directory-control operations. They
are present on `.git`, `.git\objects`, and `.git\refs`, and are inherited by
their descendants. This explains both observed failures:

- `git add -A` cannot create `.git\index.lock`;
- a custom index outside `.git` still fails when Git tries to write an object
  into `.git\objects`.

The interactive user is `tamil\tamil` with SID
`S-1-5-21-1245576344-1386300749-3014368173-1001`. The project root is owned by
`TAMIL\tamil` and has Modify access, but `.git` has the additional explicit
denies. The mismatch indicates a managed sandbox/ACL identity layer rather
than an ordinary project-file permission problem.

## Diagnostic commands and results

### Identity

```text
whoami
whoami /user
whoami /groups
```

Result: `tamil\tamil`, medium-integrity interactive token, user SID shown
above. The local Administrators group is present as deny-only, so this shell is
not elevated.

### Project and Git ACLs

```text
icacls C:\PROJECT\KnowFlow-AI
icacls C:\PROJECT\KnowFlow-AI\.git
icacls C:\PROJECT\KnowFlow-AI\.git\config
icacls C:\PROJECT\KnowFlow-AI\.git\objects
icacls C:\PROJECT\KnowFlow-AI\.git\refs
```

Project root: owner `TAMIL\tamil`; Modify access is available through the
project ACLs. `.git`: owner `TAMIL\tamil`, but explicit `(DENY)(W,D,Rc,DC)`
entries exist for both managed SIDs, with inherited deny entries below it.
`.git\config` has the same deny entries. `.git\objects` and `.git\refs` have
the same deny entries.

PowerShell `Get-Acl` confirmed the owner as `TAMIL\tamil` for the project root,
`.git`, and `.git\config`.

### Git configuration and locks

```text
git --version
git config --local --list --show-origin
Get-ChildItem C:\PROJECT\KnowFlow-AI\.git -Recurse -Force -File
```

Git version: `2.55.0.windows.3`.

The local config contains only standard repository settings (`core.repositoryformatversion`,
`core.filemode`, `core.bare`, `core.logallrefupdates`, `core.symlinks`, and
`core.ignorecase`). No remote or credential configuration is present.

No `.git\index` exists because staging has never succeeded. No
`.git\index.lock`, config lock, HEAD lock, or other Git lock file exists.

### Git process contention

```text
Get-Process -Name git,git-remote-https,git-lfs
```

Result: no matching Git process is running. Lock contention is not the cause.

### Windows security checks

Read-only checks were attempted without changing policy:

- `Get-MpComputerStatus`: access denied for the current token, so Defender
  state could not be independently read;
- `Get-AppLockerPolicy`: unavailable because the cmdlet is not installed in
  this PowerShell environment;
- Code Integrity operational-event query: no actionable matching event was
  returned;
- no Defender/Application Control setting was disabled or bypassed.

These checks do not prove that security software is uninvolved, but the direct
ACL evidence is sufficient to explain the Git failure.

## Current permissions summary

| Path | Owner | Relevant result |
|---|---|---|
| `C:\PROJECT\KnowFlow-AI` | `TAMIL\tamil` | Modify access; normal project writes work |
| `.git` | `TAMIL\tamil` | Explicit deny entries for two managed SIDs |
| `.git\config` | inherited/owner `TAMIL\tamil` | Explicit deny entries; readable, not safely writable by Git |
| `.git\objects` | inherited | Explicit deny entries block object creation |
| `.git\refs` | inherited | Explicit deny entries block ref updates |
| `.git\index` | absent | Cannot inspect ownership because staging never created it |
| `.git\index.lock` | absent | No lock contention; creation is denied |

## Safe recovery recommendation

Do not use broad recursive permission changes on the project and do not delete
or recreate `.git` in this environment.

The project owner/environment owner should choose one of these controlled
options:

1. Provide a Git-enabled workspace or original clone where the current Git
   process identity has Modify access to `.git`, `.git\objects`, `.git\refs`,
   `.git\logs`, and the index/lock path.
2. If this workspace must be used, approve a narrowly scoped ACL remediation
   for `.git` only, granting the actual Git process identity the ability to
   create/update/delete `.git\index.lock`, index entries, objects, refs, and
   logs. The two explicit deny entries must be reviewed by the environment
   owner before any removal or replacement.
3. After permission remediation, run `git add`, inspect staged files, and
   create the approved baseline commit. Do not push.

Any ACL remediation is a privileged/environment-owner action and was not
performed here. The exact requested capability is Git metadata Modify access,
not broad access to the application tree and not a Windows security-policy
change.

## Files modified

Only this diagnosis report was created:

```text
docs/development/phase-08-stage-01.4.3.1-git-permission-diagnosis.md
```

No application code, migrations, `.git` contents, permissions, commits, or
remote repositories were modified.

## Final conclusion

The staging failure is caused by explicit managed ACL denies on `.git` and its
object/ref storage, not by a stale `index.lock` or another Git process. Safe
recovery requires project-owner/environment-owner approval for a narrowly
scoped Git metadata permission remediation or use of a properly writable Git
workspace.

Stop here and wait for approval.
