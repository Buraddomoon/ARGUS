# ADR-030: Greenbone: import exported XML first and read over GMP, never starting scans

## Status

Accepted

## Date

2026-12-16

## Context

ARGUS needs to ingest Greenbone/OpenVAS results while remaining useful without a Greenbone installation. Exported reports support that workflow before an authenticated connection to Greenbone is available. The [import requirements](../../product/requirements.md) cover both XML files (`RF-IMP-02`) and report retrieval over GMP (`RF-IMP-08`).

## Decision

- Start with an importer for exported Greenbone report XML. Treat the XML as untrusted and parse it with `defusedxml`. Import the host, network vulnerability test identifier (NVT OID), referenced CVEs, severity, quality of detection (QoD), port, and evidence.
- Add authenticated, read-only access over the Greenbone Management Protocol (GMP) later. Use `python-gvm` and its `get_reports` operation to retrieve existing reports over TLS with a dedicated account that has only the permissions needed to read reports. Send retrieved reports through the same importer. Follow the [GMP trust boundary](../../security/threat-model.md#trust-boundaries) for outbound access. ARGUS never creates scan tasks or starts Greenbone scans. The [technology reference](../technology.md#backend-and-workers) records the `python-gvm` license as GPL-3.0-or-later, compatible with the ARGUS AGPL-3.0 license under the GPLv3 terms.
- Document the Greenbone Community lab as optional and keep it outside the main Compose configuration. The project owner provides and maintains the lab instance. The lab documentation records the machine resources and feed synchronization time it requires.
- Accept the GMP connector only after it retrieves at least one existing report from a real Greenbone Community lab instance and successfully imports it. The instance must be available for this verification. Use a mocked GMP server only for automated tests.

## Alternatives considered

**Require Greenbone in the main Compose configuration.** A bundled instance adds machine and feed synchronization costs that the demo does not require.

## Consequences

- ARGUS remains useful without Greenbone. Exported XML can be imported independently of the live connector.
- Greenbone report XML varies across versions. Keep fixtures for each supported version.
- The deliveries that cite this decision implement it. Changes to the decision require a new ADR that supersedes this one.
