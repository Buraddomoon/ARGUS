# ADR-001: One ARGUS product joining the unified scanner and risk management, with web and CLI

## Status

Accepted

## Date

2026-12-16

## Context

ARGUS stands for Automated Risk Grading and Unified Scanner. The product brings
together application security scanning with real tools and vulnerability
management that imports external reports and prioritizes findings by risk. The
owner requested both a web application and a CLI to support day-to-day operation,
developer workflows and CI.

## Decision

- ARGUS is one product with one backend. The Unified Scanner is one source of
  observations for Automated Risk Grading, alongside imported reports.
- A project is an asset of type `application` with AppSec context. Code,
  dependency, image, network and DAST findings share one lifecycle, risk
  assessment and SLA model.
- The web application and the connected CLI use the same OpenAPI contract. The
  backend owns the shared business rules, and no business rule lives only in a
  client.
- Local CLI normalization and severity gate results are provisional feedback for
  the developer. For an uploaded execution, the server renormalizes the scanner
  output and determines the official findings, priorities and gate decision.
- Web and CLI parity is defined by the [end-to-end flow tables](../../product/scope.md#end-to-end-flows)
  referenced by the README and the [web and CLI parity table](../../api/rest-v1.md#web-and-cli-parity)
  delivered in issue #10. Those tables specify where each workflow step or
  capability is available, including interface-specific operations.

## Alternatives considered

- Two products integrated through an API. This would duplicate identity, assets
  and the finding lifecycle.
- Web only. This would leave the CLI request unmet and lose the CI use case.

## Consequences

- The combined product has a larger delivery scope. The
  [milestone plan](../../product/scope.md#scope) phases the work.
- Priority, SLA and reporting apply equally to SAST and Greenbone/OpenVAS
  findings while accounting for differences in their inputs. SAST findings have
  no CVSS, so the risk engine uses normalized severity for those findings.
- The deliveries that cite this decision implement it. Any change to the
  decision requires a new ADR that supersedes this one.
