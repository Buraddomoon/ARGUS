# ADR-019: Detected secrets are never persisted; integration credentials are encrypted

## Status

Accepted

## Date

2026-12-16

## Context

Gitleaks can find sensitive values in source code and Git history. ARGUS needs to identify repeated detections without retaining those values. Integrations use credentials that ARGUS must recover when it connects to external systems. [Security requirements](../../product/non-functional-requirements.md#non-functional-requirements)

## Decision

### Detected secrets

- The worker processes raw Gitleaks output in memory, computes an HMAC-SHA256 of the secret with the instance pepper, and builds a masked preview. It discards the secret value and removes the unredacted output from the workspace. Redact Gitleaks output before writing any copy. Keep detected secret values out of the database, logs, reports, and notifications.
- The finding may permanently retain only the HMAC, masked preview, rule, file, line, and commit as secret evidence. The preview may reveal up to the first four and last two characters, with the total number of visible characters capped at one third of the secret's length.
- The same value has the same HMAC within one instance. The server uses that HMAC with the repository, rule, and file path in the finding fingerprint. [ADR-012](0012-fingerprints.md)
- This rule takes precedence over retention for originals and raw artifacts, and applies to CLI bundles and imports. Every path must remove detected secret values before persistence. [ADR-006](0006-database.md) · [ADR-004](0004-openapi-contract.md)
- Detected secret values stay on the developer's machine during local scans. A CLI results bundle carries redacted output. A secret received in a bundle has no instance HMAC. Its fingerprint uses the repository, rule, path, and masked context. The server flags it as `hmac: unavailable` and proposes any match with a server-scanned secret for human review.

### Integration credentials

- Encrypt integration credentials at rest with AES-256-GCM. Load the encryption key from a file or an environment variable outside the database. The API never returns these credentials.
- Document key rotation and backup and recovery for the external key. Keep old key versions available for recovery until the backups encrypted with them expire, with old keys disabled for new writes.

## Alternatives considered

**Rely solely on Gitleaks `--redact`.** Redaction alone removes the input needed to recognize the same secret across files.

## Consequences

- ARGUS can deduplicate repeated detections without storing the secret value. Cross-instance identity matching has no guarantee.
- Losing the encryption key makes credentials encrypted with that key unrecoverable. Recovering a database backup requires the corresponding key backup.
- The deliveries that cite this decision implement it. Changes to the decision require a new ADR that supersedes this one.
