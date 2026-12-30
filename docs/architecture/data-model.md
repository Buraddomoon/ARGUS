# Data model

**Conventions:** PostgreSQL 18, typed SQLAlchemy 2.1, Alembic with a constraint naming convention · UUIDv7 primary keys · `created_at`/`updated_at` as `timestamptz` in UTC · enums as `text` + `CHECK` · original scanner/import data in size-limited `JSONB`, full raw output in an artifact with hash and retention · insert-only history tables (`*_history`, `audit_event`) protected by triggers · composite indexes for finding filters, partial indexes for open findings, unique `(asset_id, fingerprint)` over findings not merged into another · an `is_demo` flag on root entities.

| Module | Entities |
|---|---|
| Identity | `User`, `Role`, `UserRole`, `Session`, `ApiToken`, `MfaSecret` |
| Audit | `AuditEvent` |
| Organization | `Organization` (singleton), `BusinessUnit` |
| Assets | `Asset`, `AssetIdentifier`, `AssetObservation`, `AssetOwner`, `AssetRelation`, `AssetIdentityReview` |
| Projects | `Project` (1:1 extension of an application `Asset`), `Repository` (1:1 extension of a repository `Asset`), `ProjectRepository` (link with history), `RepositoryRevision`, `ScanConfiguration`, `RulePack` |
| Scans | `ScanExecution`, `ScannerExecution`, `RawArtifact`, `ScanLog`, `Coverage` |
| Import | `DataSource`, `ImportJob`, `ImportRecordError`, `FieldMappingTemplate` |
| Catalog | `Vulnerability`, `VulnerabilityAlias`, `VulnerabilityRelation`, `VulnerabilityReference`, `VulnerabilityMetric`, `Weakness` (CWE), `EPSSRecord`, `KEVRecord`, `IntelligenceSyncRun`, `IntelligenceChange` |
| Occurrences | `Observation`, `Finding`, `FindingEvidence`, `FindingHistory`, `FindingComment`, `FindingCorrelation` |
| Risk | `RiskPolicy`, `RiskAssessment`, `RiskOverride`, `AssetRiskSnapshot`, `ProjectRiskSnapshot`, `OrgSnapshot` |
| Remediation | `Remediation`, `RemediationFinding`, `RemediationAsset`, `RemediationHistory`, `RemediationEvidence`, `VerificationResult` |
| SLA | `SLAPolicy`, `SLAClock`, `HolidayCalendar`, `DueDateChange` |
| Exceptions | `RiskAcceptance`, `FalsePositiveDecision` |
| SBOM | `Sbom`, `Component`, `SbomComponent` |
| DAST | `DastTarget`, `DastAuthorization` |
| Shared REST API | `IdempotencyReceipt` |
| Outbox | `OutboxEvent`, `OutboxDelivery` |
| Automation | `Schedule`, `AutomationRun` |
| Notifications | `NotificationRule`, `Notification`, `DeliveryAttempt` |
| Integrations | `Integration`, `EncryptedCredential`, `WebhookEndpoint` |
| Reports | `Report` |

```mermaid
erDiagram
  ASSET ||--o{ ASSET_IDENTIFIER : has
  ASSET ||--o{ ASSET_RELATION : relates
  ASSET ||--o| PROJECT : "is (application)"
  ASSET ||--o| REPOSITORY : "is (repository)"
  PROJECT }o--o{ REPOSITORY : "links (with history)"
  REPOSITORY ||--o{ REPOSITORY_REVISION : has
  SCAN_EXECUTION ||--o{ SCANNER_EXECUTION : runs
  SCANNER_EXECUTION |o--o{ OBSERVATION : "produces (exclusive)"
  IMPORT_JOB |o--o{ OBSERVATION : "produces (exclusive)"
  OBSERVATION }o--o| ASSET_IDENTITY_REVIEW : "waits for identity"
  OBSERVATION }o--o| FINDING : "aggregated into"
  FINDING }o--|| ASSET : "occurs on"
  FINDING }o--o| VULNERABILITY : "instance of"
  FINDING |o--o| FINDING : "merged into"
  VULNERABILITY }o--o{ VULNERABILITY : "related CVEs (not aliases)"
  VULNERABILITY ||--o{ VULNERABILITY_METRIC : "CVSS per source"
  VULNERABILITY ||--o| KEV_RECORD : "listed in"
  VULNERABILITY ||--o{ EPSS_RECORD : "daily score"
  FINDING ||--o{ RISK_ASSESSMENT : "assessed by"
  RISK_POLICY ||--o{ RISK_ASSESSMENT : versions
  FINDING }o--o{ REMEDIATION : "fixed by"
  FINDING ||--o{ VERIFICATION_RESULT : verifies
  FINDING ||--o{ RISK_ACCEPTANCE : "requests, at most one active"
  FINDING ||--o{ FINDING_HISTORY : history
  OUTBOX_EVENT ||--o{ OUTBOX_DELIVERY : "records per consumer"
```

**Integrity rules**
- `Finding.asset_id` is mandatory; `vulnerability_id` is optional (SAST, secrets and DAST may have no CVE). An observation whose asset is ambiguous keeps `finding_id` empty and waits in `AssetIdentityReview`; it becomes part of a finding only after the decision.
- A source result that cites several CVEs (a Greenbone NVT, a SARIF rule) is **one** finding: `vulnerability_id` points to the source's own catalog entry (for example the NVT OID) and the cited CVEs are linked to it through `VulnerabilityRelation`. A relation is not an alias: aliases are names of the same vulnerability (CVE, GHSA, OSV ID), related CVEs are distinct vulnerabilities cited by one result. KEV, EPSS and CVSS inputs come from the worst related CVE, named in the explanation; counts by CVE use these links and never multiply findings.
- `Observation` has exactly one origin: `scanner_execution_id` or `import_job_id` (a `CHECK` requires one and only one). There are no manual observations: a manual validation is a `VerificationResult`, not an observation. It stores `fingerprint`, the size-limited original and the normalized fields.
- **Identity:** identifiers are **strong** (image digest, repository URL, PURL, external scanner ID inside its source namespace, MAC) or **weak** (IP, hostname, FQDN). Only an active strong identifier is unique per type, value and source namespace; weak identifiers can be shared by several assets at the same time and never force a merge — conflicts go to the review queue. Merge and split are reversible and keep origin, decisions and counts. When a merge makes two findings share `(asset_id, fingerprint)`, the finding of the absorbed asset is marked `merged_into` the surviving one: it keeps its observations, decisions and history, leaves the open counts and the unique index, and new observations go to the surviving finding. Undoing the merge clears `merged_into` and moves back the observations received in between whose identifiers resolve to the restored asset.
- A repository can be linked to several projects (`ProjectRepository`, with link history). A scan runs in the context of one project and uses that project's configuration; its findings belong to the repository asset, so organization totals count each finding once whatever the number of projects, and project totals are views over the linked repositories.
- **Time:** every observation stores `observed_at` (when the source saw it), `received_at`, `processed_at` and the parser or mapping version. `first_seen` is the earliest `observed_at` known and moves back when a late, older report arrives, while `created_at` keeps when ARGUS registered the finding; `last_seen` never moves backwards. Reprocessing an identical file records an audit receipt, not a new measurement. A late file goes to history, recalculates the daily snapshots of the days it touches and the durations derived from them, and never overrides a newer state or decision.
- `RiskAssessment` stores a snapshot of its inputs, `policy_version`, priority, CVSS-only priority, factors, explanation and gaps; it is never overwritten.
- `RiskAcceptance` keeps one row per request (history) and at most one active row per finding (partial unique index); `expires_at` is mandatory and capped by policy. A finding has at most **one active decision of either kind**: requesting a risk acceptance while a false-positive decision is active, or the reverse, is refused until the active one ends. `FalsePositiveDecision` records its scope (finding, fingerprint or rule + path, inside one project or repository) and the rule version it judged.
- `SLAClock` records the applied policy; due dates only change through `DueDateChange` with a justification.
- A generated `Report` stores its file and its frozen data (filters, reference instant, policy versions and totals). While the file is retained, downloading it is the reproduction; after it expires, the frozen data and totals remain and a new generation is a new report with its own instant, never a copy of the old one.
- **Minimization comes first:** secret values are replaced by an HMAC (computed on the server with the instance pepper) and a masked preview before anything is stored — raw artifacts, logs, CLI bundles and imported reports included. A secret that arrives already masked in a CLI bundle has no instance HMAC; its identity is limited and a match with a server-scanned secret is only proposed for review ([ADR-019](decisions/README.md#adr-019)). For every other class the retention policy defines what is kept, for how long and what remains:

| Class | Kept while retained | Kept after expiry |
|---|---|---|
| Raw artifact (scanner output, uploaded report) | the minimized file, hash, size, format version | hash, size, format version, source and the normalized fields extracted |
| Observation original (`raw` JSONB) | size-limited original | normalized fields, fingerprint, source and execution reference |
| Code snippet evidence | numbered snippet without secrets | file, line range and hash |
| Logs | full | a summary on the execution |
| Idempotency receipt (`idempotency_receipt`) | the original JSON response is available for replay for 24 hours. A scheduled cleanup removes expired bodies in batches. | the scope and request digests, original status, `Location`, resource UUID and replay deadline remain permanently, including after resource deletion |
| Findings, decisions, assessments, verification results, history, audit | permanent | permanent |

After expiry a finding, comparison or decision still explains itself: the permanent record names the evidence that existed, its hash and the expiry date. The same policy applies to the CLI, imports, reports and the demo.
