# Functional requirements

Use the stable IDs in the tables to trace requirements to the delivery and verification issues that cite them.

**Identity and access (`IAM`)**

| ID | Requirement |
|---|---|
| `RF-IAM-01` | Login with user and password; web session through a secure cookie; logout; idle and absolute expiry. |
| `RF-IAM-02` | Roles Administrator, Analyst, Owner and Viewer; permissions checked in the backend by resource, action and scope (assigned assets/projects). |
| `RF-IAM-03` | User management: create, deactivate, change role, reset password, revoke sessions; last-administrator protection. |
| `RF-IAM-04` | Personal and service tokens with scopes, expiry and revocation, used by the CLI and CI. |
| `RF-IAM-05` | Specific permission to approve risk acceptance. |
| `RF-IAM-06` | Optional TOTP MFA, mandatory for administrators when enabled. |

**Audit (`AUD`)**

| ID | Requirement |
|---|---|
| `RF-AUD-01` | Audit sensitive actions (login, roles, tokens, triage, overrides, exceptions, false positives, integrations, exports, scans, imports) with actor, target, redacted before/after, origin (web/cli/ci) and request id. |
| `RF-AUD-02` | Query, filter and export the audit trail (administrator); insert-only trail. |

**Organization (`ORG`)**

| ID | Requirement |
|---|---|
| `RF-ORG-01` | Configure the organization: name, criticality, exposure and environment scales. |
| `RF-ORG-02` | Business units and their owners. |

**Assets (`AST`)**

| ID | Requirement |
|---|---|
| `RF-AST-01` | Create, edit and deactivate assets of type server, VM, workstation, application, database, container, image, service, network device, repository and component. |
| `RF-AST-02` | Asset attributes: name, type, description, addresses, hostname, OS/version, environment, unit, owner, justified criticality, exposure, tags, state, source, creation and last observation. |
| `RF-AST-03` | Multiple identifiers (IP, hostname, FQDN, MAC, external scanner ID, image digest, repository URL, PURL) with an observation period. |
| `RF-AST-04` | Identity reconciliation (DHCP, NAT, duplicate hostnames, ephemeral instances, multiple IPs) with a human review queue for ambiguous cases; audited merge/split. |
| `RF-AST-05` | Relations between assets (part of, runs on, instance of image). |
| `RF-AST-06` | Asset observation history per source and date. |
| `RF-AST-07` | Asset risk view: open, critical, KEV, highest priority, pending, overdue, last scan, coverage and an explainable aggregated indicator. |

**Projects and repositories (`PRJ`)**

| ID | Requirement |
|---|---|
| `RF-PRJ-01` | Register projects: name, description, main language, framework, owner, tags, criticality, environment, state. |
| `RF-PRJ-02` | Attach local repositories inside authorized roots, check access and define the analyzed branch. |
| `RF-PRJ-03` | Detect languages, manifests and lockfiles without executing anything from the repository. |
| `RF-PRJ-04` | Record revisions (commit, branch, author, date) and the history of analyses and vulnerabilities per commit. |
| `RF-PRJ-05` | Per-project analysis configuration: scanners, rules, included/excluded paths and limits. |
| `RF-PRJ-06` | Import, validate and version custom Semgrep rules, recording origin and hash, without running embedded code. |
| `RF-PRJ-07` | Authorized GitHub repositories: metadata, selection, commits and per-commit scans. |

**Scans and scanners (`SCN`)**

| ID | Requirement |
|---|---|
| `RF-SCN-01` | Create a scan from the web, CLI, CI or a schedule for a project/revision with selected tools. |
| `RF-SCN-02` | States CREATED, QUEUED, PREPARING, RUNNING, PARSING, NORMALIZING, CORRELATING, COMPLETED and terminal FAILED, CANCELLED, TIMED_OUT, PARTIAL_SUCCESS. |
| `RF-SCN-03` | Execution in workers with bounded concurrency, timeouts, cancellation, controlled retries and temporary file cleanup. |
| `RF-SCN-04` | Record per tool: version, rules/database, duration, status, logs, coverage and error. |
| `RF-SCN-05` | One failing tool does not invalidate the valid results of the others; explicit consolidated status. |
| `RF-SCN-06` | Progress and logs visible on the web and in the CLI (`--follow`). |
| `RF-SCN-07` | SAST with Semgrep Community Edition. |
| `RF-SCN-08` | SCA with OSV-Scanner: direct and transitive dependencies, affected and fixed versions when available. |
| `RF-SCN-09` | Secrets with Gitleaks over the directory and Git history, according to the configured scope. |
| `RF-SCN-10` | Trivy over authorized local images, filesystems and supported configuration. |
| `RF-SCN-11` | SBOM with Syft in CycloneDX JSON. |
| `RF-SCN-12` | Baseline/passive DAST with OWASP ZAP on an authorized target. |
| `RF-SCN-13` | Scanner status: version, image, database and health. |

**Import (`IMP`)**

| ID | Requirement |
|---|---|
| `RF-IMP-01` | Upload with size limit, hash, format and version detection. |
| `RF-IMP-02` | Formats: Trivy JSON, Greenbone/OpenVAS report XML, SARIF 2.1.0, CycloneDX, generic CSV and JSON and the CLI results bundle. |
| `RF-IMP-03` | Preview and field mapping for CSV/JSON with reusable templates. |
| `RF-IMP-04` | Idempotency: re-importing the same report does not duplicate findings. |
| `RF-IMP-05` | Per-record errors without invalidating the batch, with a view of the problems. |
| `RF-IMP-06` | Import record: source, file, hash, format version, date, owner, total, valid, rejected, errors, result. |
| `RF-IMP-07` | Attach imported records to assets through the identity resolver. |
| `RF-IMP-08` | Authenticated read access to Greenbone reports over GMP, without starting scans. |

**Findings (`FND`)**

| ID | Requirement |
|---|---|
| `RF-FND-01` | Normalized finding model (project/asset, scan, tool, type, title, description, severities, confidence, CWE/CVE/GHSA/OSV, file, line, component, evidence, references, status, priority, dates, commit, history) preserving the original. |
| `RF-FND-02` | Normalized and original severity, and confidence. |
| `RF-FND-03` | Deterministic fingerprint per finding type, resistant to line changes. |
| `RF-FND-04` | Correlation of equivalent/related detections across sources, with human review of ambiguous cases and without deleting evidence. |
| `RF-FND-05` | Listing with filters (severity, priority, type, tool, status, owner, asset, project, KEV, EPSS, CWE, dates), search, sorting and pagination. |
| `RF-FND-06` | Detail with evidence, location, numbered snippet, rule, description, impact, recommendation, references, history and origin. |
| `RF-FND-07` | Dependency views (package, version, ecosystem, advisory, fixed versions, direct/transitive) and masked secret views. |
| `RF-FND-08` | First and last observation and identifying commit. |

**Vulnerability management (`VM`)**

| ID | Requirement |
|---|---|
| `RF-VM-01` | States NEW, CONFIRMED, IN_PROGRESS, FIXED_PENDING_VERIFICATION, VERIFIED_FIXED, FALSE_POSITIVE, ACCEPTED_RISK, REOPENED with validated transitions. |
| `RF-VM-02` | Owner, comments, justifications, due date, commit links, references and state history. |
| `RF-VM-03` | Audited bulk actions. |
| `RF-VM-04` | Disappearing from a partial or failed scan never closes a finding. |
| `RF-VM-05` | Regression: a fixed finding that reappears returns as REOPENED and notifies. |

**Intelligence (`INT`)**

| ID | Requirement |
|---|---|
| `RF-INT-01` | CISA KEV: sync the official feed, date added, published data and history. |
| `RF-INT-02` | EPSS: score, percentile, date, model version and history; batch load from the daily CSV and point lookups through the API. |
| `RF-INT-03` | CVE/NVD: description, dates, references, CWEs, affected products/versions, CVSS 3.1/4.0 metrics per source, state (rejected/updated), with CVE Program fallback. |
| `RF-INT-04` | OSV: package advisories, aliases, affected ranges and fixed versions. |
| `RF-INT-05` | CWE catalog and mapping to the OWASP Top 10. |
| `RF-INT-06` | Per-value provenance (source, retrieval, publication, state), cache and offline operation with a visible date. |
| `RF-INT-07` | Rate limiting, backoff, integrity and history of relevant changes (e.g. added to KEV, CVSS changed). |
| `RF-INT-08` | Divergence between sources preserved and shown, never silently resolved. |

**Risk (`RSK`)**

| ID | Requirement |
|---|---|
| `RF-RSK-01` | Deterministic, versioned risk engine considering CVSS, EPSS, KEV, criticality, exposure, environment, impact, fix availability, exploitation, compensating controls, confidence and service context. |
| `RF-RSK-02` | Output in configurable levels (P0 Emergency to P4 Low) with a text explanation, factors and data gaps. |
| `RF-RSK-03` | Distinguish zero, unknown, unavailable and not applicable. |
| `RF-RSK-04` | Configurable, versioned policies, validated and simulated before activation. |
| `RF-RSK-05` | Manual override with previous and new priority, author, justification, date and history. |
| `RF-RSK-06` | Compare CVSS-only priority with contextual priority, showing the reason for the difference. |
| `RF-RSK-07` | Recalculate when data changes (KEV, EPSS, asset, policy, status), recording a new assessment. |
| `RF-RSK-08` | Explainable aggregated indicator per asset/project, labeled as an internal indicator. |
| `RF-RSK-09` | No fictitious CVSS for SAST; the presence of a CVE does not imply exploitability. |

**Remediation (`REM`)**

| ID | Requirement |
|---|---|
| `RF-REM-01` | Remediation with title, description, findings and assets, owner, priority, due date, status, instructions, evidence, history, comments, completion and validation. |
| `RF-REM-02` | States OPEN, TRIAGED, ASSIGNED, IN_PROGRESS, MITIGATION_APPLIED, PENDING_VERIFICATION, VERIFIED_FIXED, ACCEPTED_RISK, FALSE_POSITIVE, REOPENED. |
| `RF-REM-03` | Evidence: new result, version upgrade, configuration change, commit, mitigation, technical comment. |
| `RF-REM-04` | Upgrade suggestion based on the fixed version reported by the source, citing it. |
| `RF-REM-05` | Grouping suggestion (e.g. one upgrade fixing several CVEs). |

**Verification (`VER`)**

| ID | Requirement |
|---|---|
| `RF-VER-01` | Verify a fix by comparing before/after observations with equivalent coverage. |
| `RF-VER-02` | Outcomes VERIFIED_FIXED, STILL_PRESENT, INCONCLUSIVE, SCAN_FAILED, NOT_REASSESSED, COVERAGE_CHANGED, NEW_RELATED, NEEDS_MANUAL_REVIEW. |
| `RF-VER-03` | Authorized manual validation with justification. |
| `RF-VER-04` | Compare scans, imports and commits: new, resolved, persistent and inconclusive. |

**SLA (`SLA`)**

| ID | Requirement |
|---|---|
| `RF-SLA-01` | SLA policies by priority, environment, criticality, asset type and unit; calendar or business days. |
| `RF-SLA-02` | Due-date calculation recording the applied policy; due-date changes audited, no silent retroactivity. |
| `RF-SLA-03` | Alerts before the due date, overdue items, escalation and statistics. |
| `RF-SLA-04` | The KEV due date shown as a reference, not as an obligation. |

**Exceptions (`EXC`)**

| ID | Requirement |
|---|---|
| `RF-EXC-01` | Risk acceptance: request, approve/reject with the specific permission, justification, compensating controls and expiry. |
| `RF-EXC-02` | Expiry returns the finding to the flow, notifies and requires reassessment. |
| `RF-EXC-03` | False positive with reason, analyst, evidence, scope and optional expiry. |
| `RF-EXC-04` | Explicit distinction between false positive, inconclusive, accepted risk and fixed. |

**Automation (`AUT`)**

| ID | Requirement |
|---|---|
| `RF-AUT-01` | Routine schedule: KEV, EPSS, NVD, offline scanner databases, risk recalculation, SLA, expirations, retention, reports and recurring scans. |
| `RF-AUT-02` | Jobs with queue, timeout, retry, idempotency, logs, history and audit. |
| `RF-AUT-03` | No automation changes external systems or production. |

**Notifications (`NTF`)**

| ID | Requirement |
|---|---|
| `RF-NTF-01` | In-app, webhook (allowlist and signature) and optional SMTP channels. |
| `RF-NTF-02` | Types: new critical, KEV on a known asset, upcoming due date, overdue SLA, priority change, verified fix, reopened, integration failure; preferences per type/severity; deduplication and aggregation. |

**Reports (`RPT`)**

| ID | Requirement |
|---|---|
| `RF-RPT-01` | Technical report: scope, period, project/assets, repository/commit, tools, results, classification, CVSS/EPSS/KEV, evidence, references, fixes, owners, due dates, history, limitations. |
| `RF-RPT-02` | Executive report: summary, counts, distribution by priority, risks and critical systems, fixes and SLA, evolution, recommendations, limitations. |
| `RF-RPT-03` | HTML, JSON and CSV formats; PDF afterwards. |
| `RF-RPT-04` | Comparison between versions and periods and fix history. |
| `RF-RPT-05` | Reports without secrets, without full source code and protected against CSV injection. |
| `RF-RPT-06` | Asynchronous generation, history, download and scheduling through the web and the CLI. |

**Dashboards and analytics (`ANL`)**

| ID | Requirement |
|---|---|
| `RF-ANL-01` | Overview: assets, monitored assets, projects, recent scans, open, critical, KEV, pending, overdue SLAs, distribution, trends, top priorities, source and scanner status. |
| `RF-ANL-02` | Analytics: open, fixed, reopened, new, recurring, KEV, by priority/asset/area, mean and median MTTR, SLA met/missed, assets without recent analysis, period comparison. |
| `RF-ANL-03` | Snapshots for trends separating real reduction from coverage loss. |

**SBOM (`SBM`)**

| ID | Requirement |
|---|---|
| `RF-SBM-01` | Generate SBOMs with Syft and import CycloneDX, linked to project/asset and commit. |
| `RF-SBM-02` | Component inventory: PURL, version, license, origin, direct/transitive. |
| `RF-SBM-03` | Compare SBOMs (added, removed, changed) and export. |

**DAST (`DST`)**

| ID | Requirement |
|---|---|
| `RF-DST-01` | Authorized DAST target: lab environment, base URL, allowed hosts, authorizing owner and expiry. |
| `RF-DST-02` | Scope validation with SSRF protection: pinned DNS, blocking of networks outside the lab, controlled redirects. |
| `RF-DST-03` | Request and time limits; baseline/passive only. |
| `RF-DST-04` | Import and normalize alerts with evidence and an activity log. |

**GitHub and CI/CD (`GH`)**

| ID | Requirement |
|---|---|
| `RF-GH-01` | Connect GitHub with a least-privilege credential and show the connection state. |
| `RF-GH-02` | CI/CD gate through the CLI (exit code by policy, new findings only, SARIF) with upload through a service token. |
| `RF-GH-03` | Economical workflows for this repository (cancel redundant runs, path filters, heavy suites manual/scheduled). |

**CLI (`CLI`)**

| ID | Requirement |
|---|---|
| `RF-CLI-01` | Installation through `uv tool`/`pipx`, server profiles and the token in the system keyring. |
| `RF-CLI-02` | Parity with the web on operational flows (see the [parity table](../api/rest-v1.md#web-and-cli-parity)). |
| `RF-CLI-03` | Outputs `table`, `json`, `csv`, `sarif`, `cyclonedx`; `--quiet`, `--no-color`; documented exit codes. |
| `RF-CLI-04` | Local mode without a server: scan, severity/KEV gate and optional KEV/EPSS enrichment from a local cache. |
| `RF-CLI-05` | Interactive TUI dashboard to browse and triage. |
| `RF-CLI-06` | Help text in Brazilian Portuguese and shell completions. |

**Demonstration (`DMO`)**

| ID | Requirement |
|---|---|
| `RF-DMO-01` | Demo mode with a fictitious organization and seven scenarios (severe but barely exposed, exposed KEV, recurring, overdue SLA, fix, false positive, accepted risk) through the real services. |
| `RF-DMO-02` | Lab of own vulnerable projects (Python, JS/TS, Java, C#) and an isolated DAST web app, never exposed. |
| `RF-DMO-03` | Reproducible end-to-end demonstration flow on web and CLI. |

**Administration (`ADM`)**

| ID | Requirement |
|---|---|
| `RF-ADM-01` | Configurable retention policy with automatic cleanup. |
| `RF-ADM-02` | Integrations page: GitHub, scanners, SMTP, webhooks, connection state and settings. |
| `RF-ADM-03` | Documented and tested backup and restore. |
