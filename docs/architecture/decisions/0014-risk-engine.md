# ADR-014: Deterministic, rule- and factor-based risk engine with a versioned policy and mandatory explanation

## Status

Accepted

## Date

2026-12-16

## Context

ARGUS must explain why findings with the same technical severity can warrant different remediation priorities. Exploitation evidence and asset context can change the decision, and a reviewer must be able to reconstruct the reasoning even after the inputs or policy change.

## Decision

`argus_core` (`packages/core`) evaluates risk through the pure function `evaluate(inputs, policy)`. The same inputs and policy produce the same result without I/O. Evaluation proceeds in this order.

1. Evaluate technical severity using source-provided CVSS or the normalized severity when CVSS is absent, as specified in [ADR-013](0013-severity.md).
2. Evaluate threat using CISA KEV listings, EPSS bands and known exploitation.
3. Evaluate asset context using criticality, exposure, environment, impact, compensating controls, fix availability, detection confidence and service context.
4. Apply policy floors and ceilings. If they conflict, the floor takes precedence and the explanation records the conflict.
5. Map the score to P0 (Emergency) through P4 (Low). Use fixed-point arithmetic and round half up to one decimal place before mapping.

| Input state | Meaning |
| --- | --- |
| Known value | A source provides a usable value, including zero. |
| `unknown` | No source has the datum. |
| `unavailable` | A source exists but could not be read, or its copy is past the freshness limit. |
| `not_applicable` | The factor does not apply to the finding. |

Absence never becomes low risk. At the same evaluation moment, with the policy and all other inputs held constant, the priority with a factor `unknown` or `unavailable` must be at least as urgent as the priority with that factor omitted. If a datum disappears, such as when EPSS is no longer published or a source cannot be read and no fresh copy remains, the next assessment uses `unavailable` and the previous assessment stays in history. A subsequent assessment can have lower priority when a known input changes, for example when a fix becomes available or exposure drops.

The result includes the computed priority, CVSS-only priority, each factor with its contribution and an explanatory sentence, data gaps, and the policy version. Record factors without known values as data gaps. If no source supplies CVSS, the CVSS-only priority is `not_applicable`. Store assessments as immutable records with their input snapshots, as specified in [ADR-005](0005-domain-model.md).

Store policies as versioned YAML or JSON documents in the database. Validate each policy against its schema and simulate it before activation. [Risk prioritization](../risk-engine.md) documents the default policy v1.

## Alternatives considered

- **An opaque numeric score or machine learning.** Neither would provide the auditable reasoning required for each assessment.
- **CVSS alone.** Technical severity alone cannot account for exploitation evidence or asset context.

## Consequences

- Deliveries must make the reasoning inspectable and verify it with a scenario table covering known zero, missing and disappearing data, conflicting floors and ceilings, and priority changes driven by known inputs.
- The interface must state explicitly that policy weights reflect human judgment.
- The deliveries that cite this decision implement it. Changes to the decision require a new ADR that supersedes this one.
