# ADR-009: The analyzed repository is untrusted

## Status

Accepted

## Date

2026-12-16

## Context

Git hooks, submodules, Git filters and project scripts can cause code execution during repository preparation or analysis. Symlinks can expose host files outside the authorized repository root. Git attributes can omit or transform archived files, and replacement refs can change the objects read for the selected commit. See the [trust boundaries in the threat model](../../security/threat-model.md#trust-boundaries).

## Decision

- Accept local repositories only within authorized roots mounted read-only. Validate paths with `realpath` and never follow a symlink outside the authorized root.
- For every server-side repository scan, create a local, hook-free mirror clone inside the temporary workspace. Use ARGUS-controlled Git configuration without external filters and never inherit the source repository's `.git/config`. Run Git with `core.hooksPath=/dev/null` and `GIT_LFS_SKIP_SMUDGE=1`. Set `GIT_NO_REPLACE_OBJECTS=1` for every Git operation on the source repository or the mirror, including the Git processes Gitleaks starts to read history, so replacement refs cannot change what is scanned. Never initialize or fetch submodules.
- Set `* -export-ignore -export-subst -text -ident -working-tree-encoding` in the mirror's `info/attributes` so repository attributes cannot omit, substitute or re-encode tracked files. Run `git archive` for the selected commit from that mirror. Each file in the snapshot matches its blob in the selected commit byte for byte. The snapshot contains no `.git` directory. Mount it read-only for scanners as specified by [ADR-008](0008-scanner-isolation.md).
- When Git history is in scope for Gitleaks, reuse the same mirror. Record file coverage from the commit snapshot separately from the secret scan's Git history coverage.
- Never run the analyzed project's install, build or test commands.
- In [local CLI mode](../../development/cli.md#modes), read the working tree, including uncommitted changes. Record its commit, the `dirty` flag and the number of modified paths. On upload, the server stores this as working-tree coverage even when the commit is known. Keep commit-snapshot and working-tree coverage distinct in every coverage comparison, including fix verification.

## Alternatives considered

- Analyze the user's folder directly for server-side scans. Files could change while a scan is running, undermining reproducibility, and direct access would expose the scan to repository-controlled execution.

## Consequences

- Commit snapshots make scan results reproducible per commit when the tools, configuration and other inputs are held constant. A local working-tree scan can include changes outside that commit.
- Software composition analysis (SCA) depends on lockfiles. Document the lower coverage for projects without lockfiles.
- The deliveries that cite this decision implement it. Any change to the decision requires a new ADR that supersedes this one.
