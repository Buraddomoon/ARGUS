# ADR-012: Deterministic fingerprints per type and conservative correlation

## Status

Accepted

## Date

2026-12-16

## Context

Aggressive deduplication can hide distinct vulnerabilities. Weak deduplication creates noise by recording the same occurrence as several findings. Line numbers can shift between commits while the underlying occurrence stays the same. The domain model defines how a finding aggregates observations while preserving their origins. [ADR-005](0005-domain-model.md)

## Decision

Compute a deterministic fingerprint from the fields for each finding type.

| Finding type | Fingerprint fields |
| --- | --- |
| SAST | Repository + rule + file path + hash of normalized context + occurrence index |
| SCA | Asset + ecosystem + package + version + canonical vulnerability ID + manifest |
| Secret | Repository + rule + file path + HMAC of the secret value |
| Image or infrastructure | Asset + ID + applicable package, port or service |
| DAST | Target + plugin + normalized route + parameter |

Key SAST findings by repository so scans of the same occurrence under different projects can add observations to the same finding. Line numbers are excluded from SAST fingerprints. Within one file, number occurrences sharing the same rule and context hash in file order. The occurrence index makes their fingerprints distinct. [Conceptual data model](../data-model.md)

Resolve CVE, GHSA and OSV aliases through the vulnerability catalog. When creating an SCA finding, record the catalog's canonical ID used in its fingerprint. If a later observation's aliases and remaining SCA fingerprint fields identify one existing finding, reuse the ID recorded for that finding. For example, a newly linked CVE can add an observation to a finding whose fingerprint uses the original GHSA. When a new alias joins two catalog entries that findings already reference, preserve the existing fingerprints and propose correlations between the affected findings.

A matching fingerprint adds a new observation to the existing finding. Heuristic similarity creates a proposed `FindingCorrelation` for human review and preserves both findings and their observations.

- **Renamed or moved file.** The changed path produces a new SAST fingerprint and a new finding. When the rule and context hash match, propose a `renamed_from` correlation between the new and old findings. Verification of the old finding reports `NEW_RELATED` and withholds `VERIFIED_FIXED`.
- **Shifted occurrence index.** When the first of two identical occurrences disappears, the remaining occurrence moves from index 2 to index 1. Link the fingerprint at index 1 to the fingerprint at index 2 through a proposed `index_shifted` correlation. During verification with equivalent coverage, the finding at index 1 reports `STILL_PRESENT` because its fingerprint is observed. The finding at index 2 reports `NEW_RELATED` because the correlated fingerprint is observed. Both outcomes withhold `VERIFIED_FIXED`. [Verification outcomes](../overview.md#verification-outcomes)

Fingerprints carry a version, starting with `fp_v1`. A change to the fingerprint algorithm requires a new version and a migration that maps old fingerprints to new ones.

## Alternatives considered

**Group by CVE alone.** This would merge findings on distinct services and components.

## Consequences

- Fingerprints remain stable across commits when their inputs stay the same, including when only SAST line numbers shift.
- Deliveries implementing this decision need fixtures for line shifts and file renames.
- The deliveries that cite this decision implement it. Changes to the decision require a new ADR that supersedes this one.
