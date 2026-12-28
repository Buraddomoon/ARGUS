# ADR-023: DAST only as baseline/passive on authorized lab targets in an isolated network

## Status

Accepted

## Date

2026-12-16

## Context

Dynamic application security testing (DAST) sends requests to a running application. Accepting arbitrary destinations would let callers use ARGUS as a URL scanner or for server-side request forgery (SSRF). The [threat model](../../security/threat-model.md#trust-boundaries) defines the boundary between ZAP and the lab target.

## Decision

- Include the controlled DAST lab in [v1.0](../../product/scope.md#scope). This release decision is separate from target authorization and authorizes no target. Each lab target needs its own recorded authorization before any run.
- Before each run, require a registered target in an environment marked as lab, with a base URL and a current authorization that records the authorizing owner, expiry, and allowed hosts. Reject runs when authorization is missing, expired, or outside scope.
- Run ZAP on the internal [`dast-lab` network](../overview.md#networks-and-trust) without egress. This is the network exception defined by [ADR-008](0008-scanner-isolation.md). ARGUS generates the ZAP Automation Framework plan for baseline scanning with passive rules and enforces limits on duration and request count.
- Pin validated DNS resolutions for the run. Block IP addresses outside the lab network and block cloud metadata endpoints. Apply the same scope checks to every redirect and follow it only if the destination stays within the authorized scope.

## Alternatives considered

- **Accept arbitrary URLs.** Rejected because this would expose an unrestricted scanning and SSRF path.
- **Enable active DAST.** Deferred pending explicit future authorization and a superseding decision.

## Consequences

- Target authorization, destination validation, and network isolation restrict what ZAP can reach by design.
- In v1.0, DAST coverage is limited to the passive baseline against authorized applications in the isolated lab.
- The deliveries that cite this decision implement it. Changes to the decision require a new ADR that supersedes this one.
