# ADR-027: GitHub through a read-only fine-grained token; GitHub App as an evolution

## Status

Accepted

## Date

2026-12-16

## Context

ARGUS needs to read repositories selected by the user with the minimum GitHub permissions and without requiring paid features. Users may also choose to publish their findings to GitHub code scanning from their own CI workflows.

## Decision

- Use a fine-grained personal access token (PAT) with `contents:read` and `metadata:read` for the selected repositories. Store the token encrypted according to [ADR-019](0019-secrets-handling.md). The ARGUS token is read-only and never writes to GitHub.
- The worker uses Git askpass to authenticate an ephemeral clone. Keep the token out of scanner containers and logs. Follow [ADR-009](0009-untrusted-repository.md) for repository preparation and [ADR-008](0008-scanner-isolation.md) for scanner isolation.
- Publishing SARIF to GitHub code scanning is optional. The user's own CI workflow may upload it where code scanning is available, using the workflow's own `GITHUB_TOKEN` with `security-events: write`. Under the [outbound data policy](../../product/non-functional-requirements.md#non-functional-requirements) (`RNF-SEC-20`), ARGUS keeps findings inside the product. The user's explicit SARIF upload from their own workflow is the only allowed outbound path for findings. ARGUS requires neither CodeQL nor GitHub Advanced Security (GHAS).
- Defer a GitHub App with per-repository installation and webhooks until after v1.0.

## Alternatives considered

**Use an OAuth App with the `repo` scope.** This scope grants more access than repository reads require.

## Consequences

- Setup is simple and requires only read access to the selected repositories.
- The PAT expires. Document how to rotate it before expiry.
- The deliveries that cite this decision implement it. Changes to the decision require a new ADR that supersedes this one.
