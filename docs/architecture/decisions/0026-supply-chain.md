# ADR-026: Supply chain of ARGUS itself: locked versions, digests, signatures and dogfooding

## Status

Accepted

## Date

2026-12-16

## Context

In March 2026, the Trivy v0.69.4 release, Docker Hub images tagged `0.69.5` and `0.69.6`, and most `trivy-action` version tags were compromised. Security tools and the workflows that install them are supply-chain targets. [Upstream advisory for CVE-2026-33634](https://github.com/aquasecurity/trivy/security/advisories/GHSA-69fq-xp46-6x23)

## Decision

- Lock Python and web dependencies in the uv and pnpm lockfiles (`uv.lock` and `pnpm-lock.yaml`). See [ADR-003](0003-monorepo.md).
- Pin scanner and base images by digest. Check binaries against published checksums and verify published signatures with cosign. See [ADR-008](0008-scanner-isolation.md) for scanner image pinning in the runner.
- Pin every GitHub Action to a full commit SHA. Never reference `trivy-action` by tag. See [ADR-025](0025-git-workflow.md).
- Treat each scanner upgrade as a reviewed change with a changelog entry and new fixtures.
- Scan the ARGUS repository weekly. Start by running OSV-Scanner and Gitleaks directly, then switch the weekly scan to the ARGUS CLI scanner image with Semgrep CE, OSV-Scanner and Gitleaks. Use ARGUS's own Semgrep rules as defined in [ADR-011](0011-semgrep-rules.md). Triage the selfscan results once for v1.0.
- Record the identity of the artifact actually reviewed in each review. Use the image digest or wheel hash as applicable, alongside the source revision.

## Alternatives considered

**Use `latest` images.** Rejected because the same tag can resolve to a different image between runs.

## Consequences

- Fixed dependency versions and artifact identities make builds and scans more reproducible. Verification reduces the risk of consuming tampered artifacts.
- Scanner upgrades require recurring review work, including updates to the changelog and fixtures.
- This decision supports `RNF-SEC-19` and provides the artifact traceability needed to verify `RNF-LIC-01`. License review evidence cites `RNF-LIC-01` and records the reviewed artifact, the inventory of what it redistributes, the origin of those contents and the license review result. See the [non-functional requirements](../../product/non-functional-requirements.md#non-functional-requirements).
- The deliveries that cite this decision implement it. Changes to the decision require a new ADR that supersedes this one.
