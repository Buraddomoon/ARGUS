# ADR-024: Demo mode through the same services, marked data and an intelligence snapshot with provenance

## Status

Accepted

## Date

2026-12-16

## Context

The web app and CLI need an interactive, end-to-end demonstration that works offline and clearly identifies the fictitious organization, assets and owners. The KEV scenario uses real public CVEs while the assets and their exposure are fictitious. See the [product operating modes](../../product/scope.md#interfaces) and the [web and CLI journeys](../../product/scope.md#end-to-end-flows).

## Decision

- Start the demo with `make demo`. Because the [organization is a singleton](../data-model.md), the demo runs in its own disposable Compose project with a separate database and volumes. `make demo-reset` drops and recreates only that instance. It must never run against an operational database.
- Seed the demo through the same imports, real lab scans and domain services used by ARGUS. The seed must never insert directly into the database. A fixed demo clock recorded in the seed governs scenario dates and SLA due dates and is shared by the fixture, seed and risk scenario deliveries.
- Set `is_demo` on root entities to mark demonstration data within the isolated instance. Keep a permanent demo banner in the web app and display a demo notice in the CLI.
- Use a versioned snapshot of public intelligence for the real CVEs in the KEV scenario. Record the source, source URL and collection date with the snapshot, and keep the public records separate from the fictitious scenario context. See [ADR-015](0015-intelligence.md) for intelligence provenance.
- The light demo runs offline using synthetic report imports and the bundled intelligence snapshot. Real lab scans require the pinned scanner images to be pulled beforehand and follow [ADR-008](0008-scanner-isolation.md). Demo mode never calls a live intelligence source.

## Alternatives considered

**Hardcoded frontend data.** Rejected because it bypasses the application services and cannot demonstrate the shared web and CLI workflows end to end.

## Consequences

- The demo exercises the real code for imports, scans and domain workflows. A fixed clock makes date-sensitive scenarios reproducible.
- Refresh the public intelligence snapshot periodically and record the collection date for each version.
- Running real lab scans requires preparing the scanner images in advance. The light demo can run without them.
- The deliveries that cite this decision implement it. Changes to the decision require a new ADR that supersedes this one.
