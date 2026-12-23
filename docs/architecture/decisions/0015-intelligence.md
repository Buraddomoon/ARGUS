# ADR-015: Intelligence sources with local cache, per-value provenance and offline operation

## Status

Accepted

## Date

2026-12-16

## Context

KEV, EPSS, NVD, the CVE Program, OSV and CWE differ in format, update cadence, rate limits and availability. ARGUS needs to enrich findings during outages and offline operation, make missing data explicit and show which source data informed each risk assessment.

## Decision

Keep a local cache of validated intelligence. Use the following [upstream sources](../technology.md#intelligence-sources).

| Source | Retrieval policy |
| --- | --- |
| CISA KEV | Fetch the official JSON feed and validate it against the schema published in `cisagov/kev-data`. |
| FIRST EPSS | Import the daily CSV in batch for every CVE. Use the API only for point lookups. |
| NVD | Query API 2.0 only for CVEs present in findings. Fetch on demand and use `lastMod` windows for delta refreshes of those CVEs. Limit requests to 5 per 30 seconds without an API key or 50 per 30 seconds with a key. |
| CVE Program | Use `cvelistV5` records, including available Authorized Data Publisher (ADP) data, when NVD has yet to analyze a CVE. |
| OSV | Use the OSV API for package advisories. |
| CWE | Import the official CWE XML catalog. |

For every value, record its source, retrieval date, upstream publication date or version, and state. Preserve conflicting values with their respective provenance and keep a history of relevant changes.

Track two independent properties per source.

- **Freshness** describes the last valid copy. Record its date and age against the source's freshness limit.
- **Availability** describes whether the upstream source can be reached and read now.

During an outage or offline operation, a valid copy within the freshness limit still supplies a known value with its date. For an input without a known value, use `unavailable` if a relevant source cannot be checked and no valid copy within the freshness limit exists. This includes an unreachable source that has never synced and a source for which only an expired copy is available. Use `unknown` when all relevant sources were checked, using live data or valid copies within the freshness limit, and none contains the datum. See [Risk prioritization](../risk-engine.md) and [ADR-014](0014-risk-engine.md).

Record the edition of each intelligence input used in the immutable assessment. This includes the KEV catalog version, the EPSS score date and model version, and the CVSS source and modification date. Keep these details in the assessment's input snapshot as specified in [ADR-005](0005-domain-model.md).

## Alternatives considered

- **Mirror all of NVD.** A full mirror is unnecessary for the first releases because enrichment targets CVEs already present in findings.
- **Use a commercial intelligence source.** ARGUS requires no paid service.

## Consequences

- ARGUS can operate offline with dated intelligence and report gaps when it lacks usable data.
- Provider deliveries require sync jobs and freshness monitoring. Source status must expose availability and freshness independently.
- External lookups send only public identifiers such as CVEs and PURLs. Keep code, secrets and findings inside ARGUS. Verification evidence must name `RNF-SEC-20` and enumerate which data can leave through each channel. [Non-functional requirements](../../product/non-functional-requirements.md)
- ARGUS accepts the residual risk that lookups to NVD, EPSS and OSV can reveal which public CVEs and packages interest the instance. Offline operation with a dated local snapshot mitigates this risk by avoiding those external lookups. [Threat model](../../security/threat-model.md#accepted-residual-risks)
- The deliveries that cite this decision implement it. Changes to the decision require a new ADR that supersedes this one.
