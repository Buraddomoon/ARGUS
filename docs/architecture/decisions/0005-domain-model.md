# ADR-005: Domain model separating catalog, observation, finding, risk, remediation and exception

## Status

Accepted

## Date

2026-12-16

## Context

ARGUS needs to track a known vulnerability, a detection from one execution, an occurrence on an asset, its contextual risk, the work to fix it, evidence and exception decisions. A catalog entry can apply to several assets. Each occurrence can be observed repeatedly, assessed as its context changes and verified against the coverage of later executions. See the [conceptual data model](../data-model.md).

## Decision

| Entity | Responsibility |
| --- | --- |
| `Vulnerability` | Catalog entry for a known vulnerability. A finding can exist without a catalog entry. |
| `Observation` | What a source detected in one scanner execution or reported in one import. Each observation retains its own origin. |
| `Finding` | One occurrence at a location on an asset. It aggregates observations of that occurrence and retains its evidence and history. |
| `RiskAssessment` | Versioned assessment of a finding in its asset context. Each assessment preserves its inputs, policy version and explanation. |
| `Remediation` | Work to address findings. A remediation can cover several findings, and a finding can be linked to several remediations. |
| `RiskAcceptance` and `FalsePositiveDecision` | Separate decisions that record acceptance of a finding's risk or a determination that the detection is a false positive. |

### Asset identity

`Asset` is the universal anchor for findings. `Project` is a one-to-one extension of an application asset, and `Repository` is a one-to-one extension of a repository asset. `AssetRelation` links image, container, repository and application assets while preserving their distinct identities.

When the asset is ambiguous, the observation waits in `AssetIdentityReview` with `finding_id` unset. A finding can be created or matched for that observation once identity is resolved.

### Asset merges

1. Move identifiers, observations, relations, owners and findings from the absorbed asset to the surviving asset under a reversible merge record.
2. If two findings share `(asset_id, fingerprint)` after the move, mark the finding from the absorbed asset as `merged_into` the surviving finding. The merged finding retains its existing observations, decisions and history. It leaves open counts and the partial unique index on `(asset_id, fingerprint)`, which applies only to findings without `merged_into`. Route new observations of the occurrence to the surviving finding.
3. To undo the merge, restore the affected records using the merge record and clear `merged_into` on the restored findings. Of the observations received since the merge, move back those whose identifiers resolve to the restored asset.

## Alternatives considered

**A single vulnerability entity with a status.** This would mix catalog entries with occurrences on individual assets and prevent coverage-based verification.

## Consequences

- Observations retain the execution evidence needed for coverage-based verification and comparison. Findings provide a stable occurrence to correlate across sources.
- Separate records require more tables and joins. Queries linking these records need indexes suited to their filters and joins.
- The deliveries that cite this decision implement it. Any change to the decision requires a new ADR that supersedes this one.
