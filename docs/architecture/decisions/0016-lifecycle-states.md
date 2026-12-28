# ADR-016: Linked finding and remediation states, and verification by equivalent coverage

## Status

Accepted

## Date

2026-12-16

## Context

A finding tracks an occurrence on an asset. A remediation tracks the work to address one or more findings, and several remediations can cover the same finding. Evidence that work finished establishes that a fix was attempted. A partial scan can omit an occurrence that is still present. [ADR-005](0005-domain-model.md)

## Decision

Keep separate workflow states for findings and remediations.

| Object | States |
| --- | --- |
| Finding | `NEW`, `CONFIRMED`, `IN_PROGRESS`, `FIXED_PENDING_VERIFICATION`, `VERIFIED_FIXED`, `FALSE_POSITIVE`, `ACCEPTED_RISK`, `REOPENED` |
| Remediation | `OPEN`, `TRIAGED`, `ASSIGNED`, `IN_PROGRESS`, `MITIGATION_APPLIED`, `PENDING_VERIFICATION`, `VERIFIED_FIXED`, `ACCEPTED_RISK`, `FALSE_POSITIVE`, `REOPENED` |

Remediation changes propagate to linked findings through the finding state machine. A finding linked to several open remediations follows the least advanced one. Once the linked open remediations have reached `MITIGATION_APPLIED` or `PENDING_VERIFICATION`, the finding can move to `FIXED_PENDING_VERIFICATION` under the precedence rules. Only a verification result can set the finding to `VERIFIED_FIXED`. [Finding and remediation states](../overview.md#finding-and-remediation-states)

Verification uses the most recent execution covering the finding's scope whose observed time follows the recorded fix. Return `VERIFIED_FIXED` only when that execution succeeds and does not observe the finding under equivalent coverage. Equivalence requires the same asset and tool, with equivalent tool version, rules or database, and scope. Failed or partial runs and unknown coverage cannot establish a fix. The other outcomes are `STILL_PRESENT`, `INCONCLUSIVE`, `SCAN_FAILED`, `NOT_REASSESSED`, `COVERAGE_CHANGED`, `NEW_RELATED`, and `NEEDS_MANUAL_REVIEW`. A related fingerprint can indicate that the occurrence moved and calls for `NEW_RELATED` under the verification rules. [Verification outcomes](../overview.md#verification-outcomes), [ADR-012](0012-fingerprints.md)

The finding state machine applies the rules in the order defined by the README's State precedence reference. It gives priority to an active false-positive decision that covers the fingerprint, followed by an active risk acceptance, regression, and verification. Issues [#213](https://github.com/Buraddomoon/ARGUS/issues/213) and [#226](https://github.com/Buraddomoon/ARGUS/issues/226) must use that single rule set and test it with the same cases. Events apply by observed time. When two decisions have the same observed time, apply them in the order they were recorded, using the database sequence. [README reference](../../../README.md#state-precedence), [State precedence](../overview.md#state-precedence), [Events out of order](../overview.md#events-out-of-order)

## Alternatives considered

**Automatically close findings that disappear from a later result.** Partial or changed coverage can hide findings that are still present, so automatic closure would overstate the number of proven fixes.

## Consequences

- A finding can be counted as verified fixed only when the verification evidence proves the fix. A later observation can reopen it under the precedence rules.
- Record coverage for every execution and import so verification can establish equivalence and retain its evidence. [Functional requirements](../../product/requirements.md)
- The deliveries that cite this decision implement it. Changes to the decision require a new ADR that supersedes this one.
