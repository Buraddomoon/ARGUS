# Risk prioritization

The risk engine is a pure function, `evaluate(inputs, policy)`, in `argus_core`. It works in five steps:

1. **Technical severity** — CVSS from a source (NVD, CNA, ADP, advisory) or, when there is none (SAST, secrets, DAST), the normalized severity, flagged as “no CVSS”.
2. **Threat** — CISA KEV listing, EPSS bands and known exploitation.
3. **Context** — asset criticality, exposure, environment, impact, compensating controls, fix availability, detection confidence and service context.
4. **Precedence rules** — floors and ceilings (for example, KEV never lowers a priority, and missing EPSS never lowers a priority).
5. **Mapping** to P0 (Emergency) … P4 (Low).

Every input has **four states**: a known value (zero is a known value), `unknown` (no source has the data), `unavailable` (a source exists but could not be read, or its copy is past the freshness limit) and `not_applicable` (the factor does not apply, e.g. CVSS for a secret). **Absence never turns into low risk:** a factor without a known value contributes nothing that lowers the priority and is listed as a data gap. Rules of the default policy:

- **Missing EPSS never lowers:** the priority computed with EPSS `unknown` or `unavailable` is never lower than the priority of the same inputs with the EPSS factor removed; a known EPSS lowers a priority only through an explicit policy rule. The engine uses the most recent EPSS record and shows its date. This compares two calculations of the same moment; it does not promise that a finding's priority never goes down over time — a new assessment can be lower when a known input changes (a fix becomes available, exposure drops).
- **Availability versus freshness:** a source that is down while its last copy is within the freshness limit still gives a known value from that copy, with its date; the input becomes `unavailable` only when no valid copy within the limit exists.
- **Several related CVEs:** for a finding whose source cites several CVEs, KEV, EPSS and CVSS come from the worst related CVE (listed in KEV first, then highest EPSS, then highest CVSS), and the explanation names it.
- **CVSS-only priority** is `not_applicable` when no source gives a CVSS (SAST, secrets, most DAST); it is never derived from the normalized severity.
- **Floors and ceilings:** when a floor (e.g. KEV) and a ceiling (e.g. not exposed) conflict, the floor wins and the explanation records the conflict. Scores use fixed-point arithmetic with half-up rounding to one decimal before mapping; each band includes its lower bound.
- **Overrides** change the effective priority, never the computed assessment; both are shown.

| Factor | Source |
|---|---|
| Technical severity | CVSS by the metric policy, or the normalized severity when no CVSS exists |
| KEV listing | CISA KEV catalog |
| EPSS | FIRST EPSS daily file and point lookups |
| Known exploitation | KEV and intelligence notes |
| Asset criticality | asset field, set by the asset owner or an analyst with justification |
| Exposure | asset field (external, internal, isolated) |
| Environment | asset field (production, staging, development, lab) |
| Impact | asset field (business impact, set by the asset owner) |
| Compensating controls | finding context set by an analyst with justification |
| Fix availability | fixed version from the source |
| Detection confidence | normalizer and correlation |
| Service context | the service relation of the asset (port, protocol, exposed service) |

Each assessment stores the priority, the CVSS-only priority, every factor with its contribution and a sentence, the data gaps, the policy version and the reference data used (KEV catalog version, EPSS date, CVSS source and date); it is never overwritten, and the current assessment of a finding is reachable directly, without scanning its history, through the risk module's own `current_assessment` record (never a column written into another module's table); an assessment computed from older inputs never replaces a newer current one. Policies are YAML/JSON documents versioned in the database, validated by schema and simulated before activation. Overrides need a justification and are audited. Weights are judgment, not science — the interface says so.
