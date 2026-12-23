# ADR-013: Normalized severity scale preserving the original, with no fictitious CVSS

## Status

Accepted

## Date

2026-12-16

## Context

Scanners and imported reports use different severity scales. SAST findings have no CVSS score. ARGUS needs a common scale for filtering and risk assessment while preserving the values reported by each source. The [domain model](0005-domain-model.md) preserves the origin of each observation.

## Decision

- Normalize severity to `CRITICAL`, `HIGH`, `MEDIUM`, `LOW`, `INFO`, or `UNKNOWN` using a documented per-tool mapping table. Always store the original severity and confidence alongside the normalized severity.
- Map any source severity value missing from the table to `UNKNOWN`. Preserve the original value and its source, and report the unmapped value in the execution warnings.
- List unmapped values by parser version. The delivery that owns the parser reviews the list and adds the mapping row. The delivery that defines the normalized schema also defines and tests the initial table.
- Use CVSS only when supplied by NVD, a CNA, an ADP, or an advisory. Preserve the CVSS source. ARGUS never computes CVSS for SAST, secret, or DAST findings.

## Alternatives considered

**Use only the original severity.** Tool-specific scales would prevent uniform severity filters and a consistent severity input to risk assessment.

## Consequences

- Normalized severity is comparable across sources. The stored original severity and confidence retain the source's assessment.
- When CVSS is absent, the [risk engine](../risk-engine.md) uses normalized severity and labels the factor “no CVSS”. If the normalized severity is `UNKNOWN`, the assessment records a data gap. The missing severity never lowers the priority.
- The deliveries that cite this decision implement it. Changes to the decision require a new ADR that supersedes this one.
