# ADR-025: Git flow on main only for now, one branch and pull request per issue, economical CI and the existing public repository

## Status

Accepted

## Date

2026-12-16

## Context

`Buraddomoon/ARGUS` is an existing public repository licensed under [AGPL-3.0](../../../LICENSE). The owner maintains the repository and reviews and merges pull requests. On 16 December 2026, the owner chose to work without a `dev` integration branch for now.

## Decision

- Keep the repository public and licensed under AGPL-3.0. Changes to visibility or licensing require the owner's authorization. Keep secrets, real data, corporate reports and sensitive captures out of Git, logs, issues and pull requests.
- Use `main` as the only long-lived branch and the source of the integrated, reviewed state. Create one branch per authorized issue from an updated `origin/main`. Name it `<prefix>/<subject>-issue-<n>` using `feat/`, `fix/`, `refactor/`, `chore/`, `docs/` or `test/`.
- Open one pull request per issue branch, targeting `main`. Match the issue title exactly, start the body with `Refs #<n>` and fill all sections of the [pull request template](../../../.github/pull_request_template.md): Issue and target, Summary and technical decisions, Affected systems and files, Tests and evidence, Risks and limitations, and Manual validation.
- Agents never commit or push directly to `main`, force-push, merge, or change repository administration. The owner reviews and merges pull requests. Keep the issue open until the integration SHA has been confirmed in `main` and recorded on the issue, then close the issue manually.
- Run fast checks in `ci.yml` on pull requests to `main` and pushes to `main`. Use path filters to select relevant checks and set `cancel-in-progress: true` in the workflow concurrency configuration to cancel superseded runs. Run integration, scanner and end-to-end suites manually or on a schedule. Pin GitHub Actions by full commit SHA. See the [test strategy](../../development/testing.md#economical-ci).
- Acceptance issues close without a code pull request. Record the integration SHA on the issue and index the evidence for each acceptance criterion. When a versioned record is needed, add it under `docs/validation/` through a documentation pull request.
- [Release-candidate approval](../../development/testing.md#v10) freezes one SHA on `main` after the last pull request for the release. If a later merge changes that SHA before publication, approve a new candidate. With the owner's explicit authorization, tag exactly the approved SHA and publish the release from it. There is no promotion branch.

## Alternatives considered

- **Direct pushes to `main`.** Rejected because they remove review and integration evidence.
- **Full Git Flow with release and hotfix branches.** Rejected because it adds branch management overhead for a single maintainer.
- **A `dev` integration branch between issue branches and `main`.** Postponed by the owner on 16 December 2026. One maintainer reviews and integrates pull requests directly into `main`.

## Consequences

- Every change has a reviewed pull request with reproducible evidence traceable to its issue. The [contribution guide](../../../CONTRIBUTING.md#definition-of-done) defines what to record for review and integration.
- The deliveries that cite this decision implement it. Changing the workflow, including introducing an integration branch, requires a new ADR that supersedes this one.
