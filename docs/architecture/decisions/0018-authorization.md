# ADR-018: RBAC with four roles, fine-grained permissions and ownership scope

## Status

Accepted

## Date

2026-12-16

## Context

ARGUS serves the web and CLI through one backend. Users need permissions for their responsibilities and access only to the resources in their scope. The same access rules must apply to individual records, shared remediations, reports, and indicators. [Product roles](../../product/scope.md#roles)

## Decision

- Define four roles: Administrator, Analyst (Security Analyst), Owner (Developer and Asset Owner), and Viewer. Keep the resource × action permission matrix in backend code and apply the same authorization checks to web and CLI requests.
- An Owner can see the assets and projects assigned to them individually. An Owner can also see everything in a business unit only if they are registered as an owner of that unit.
- Compute aggregates, reports, and indicators using only what the requesting user can see. When a remediation spans several owners, each owner sees only the assets in their own scope. The shared remediation contributes to each owner's reports and indicators using only those assets.
- Require an explicit grant of `risk.approve` to approve risk acceptance. Authorize service tokens using their own scopes.
- Deny access by default. Every route must declare a permission, and an automated test must fail if a new route omits that declaration.

## Alternatives considered

- **Full attribute-based access control (ABAC).** Its complexity exceeds the current authorization needs.

## Consequences

- The permission matrix must evolve with every endpoint. The backend enforces the same authorization policy across the web and CLI. [REST API conventions](../../api/rest-v1.md#conventions)
- Reporting and indicator queries must apply the caller's scope before computing totals. Different owners can therefore see different totals for the same shared remediation.
- The deliveries that cite this decision implement it. Any change to the decision requires a new ADR that supersedes this one.
