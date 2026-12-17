# Product scope, roles and glossary

ARGUS is a self-hosted, open source (AGPL-3.0) platform for **Application Security** and **risk-based Vulnerability Management**. It gathers security findings from real scanners and from the reports of other tools, tells which ones matter most for the organization — and why — and follows each fix until there is evidence that it worked. **One backend** serves **two interfaces**: a **web application** and a **command-line interface** (`argus`), which also has a terminal dashboard.

ARGUS serves security analysts who triage findings and prioritize risk, developers and asset owners who track fixes for the systems they own, administrators who configure the platform and its policies, and viewers who read results within their access scope.

## Why ARGUS

The name describes its two halves:

| Part | Responsibility |
|---|---|
| **Unified Scanner** | Run real scanners over authorized code, images and lab applications, each one isolated: static analysis (SAST), dependencies (SCA), secrets, containers and configuration, SBOM and a passive DAST baseline. |
| **Automated Risk Grading** | Take in its own results and the reports of other tools, normalize and correlate them, enrich them with public threat intelligence, prioritize them with an explainable deterministic engine and follow remediation, SLA, exceptions and fix verification. |

The tools and sources behind each part are listed in [Features](#features) and the [technology stack](../../README.md#technology-stack).

ARGUS turns technical detections into traceable decisions.

```mermaid
flowchart LR
    Ingestion --> Normalization --> Correlation --> Context
    Context --> Prioritization --> Remediation --> Verification --> Reporting
```

It answers five questions:

1. Which security problems exist in my software and infrastructure?
2. Which ones carry the highest real risk and should be fixed first — and why?
3. Who owns each fix and what is the due date?
4. Did the fixes work — with which evidence and which coverage?
5. Is exposure improving or getting worse, separating real reduction from a drop in coverage?

Principles that apply everywhere:

- **Nothing is invented.** No made-up scanner result, CVE, EPSS, KEV, CVSS or dashboard number is ever presented as real. Missing data is shown as `unknown`, `unavailable` or `not_applicable`, never as zero.
- **Analyzed content is untrusted.** Repositories, images, reports and scanner output are treated as potentially malicious.
- **Only authorized targets.** ARGUS never scans networks, never runs active DAST and never changes production systems.
- **Explainability over magic.** Every priority comes with the factors and data gaps that produced it.
- **Free tools only.** No paid API or service is required.

## Features

**Inventory and identity**

- Organization, business units and configurable scales for criticality, exposure and environment.
- Asset inventory (servers, VMs, workstations, applications, databases, containers, images, services, network devices, repositories, components) with multiple identifiers, owners, relations and observation history.
- Identity reconciliation (DHCP, NAT, duplicate hostnames, ephemeral instances) with a human review queue for ambiguous cases.
- Projects and repositories — local repositories inside authorized roots and, later, GitHub repositories with least privilege.

**Unified scanning**

- Background scans with a full state machine, per-tool status, live logs, timeouts, cancellation and partial success.
- Scanners in hardened ephemeral containers: no network, read-only, non-root, all capabilities dropped, resource limits.
- SAST (Semgrep CE with an own rule pack; Opengrep as an alternative engine), SCA (OSV-Scanner, offline), secrets (Gitleaks; values are never stored), containers and configuration (Trivy), SBOM (Syft, CycloneDX 1.6) and baseline DAST (ZAP, lab only).

**Import**

- Trivy JSON, Greenbone/OpenVAS XML, SARIF 2.1.0, CycloneDX 1.4–1.7, generic CSV/JSON with a mapping wizard and reusable templates, and results bundles uploaded by the CLI.
- Streaming upload, format detection, idempotency, per-record errors and protection against XXE, zip bombs and CSV injection.
- Read-only retrieval of Greenbone reports over GMP — ARGUS never starts a network scan.

**Findings**

- One normalized model with the original data preserved, normalized and original severity, deterministic fingerprints per finding type and conservative cross-source correlation with human review.
- Filterable lists with shareable URL filters, evidence, numbered code snippets, dependency and masked secret views.

**Intelligence**

- CISA KEV, FIRST EPSS (daily CSV), NVD API 2.0 with CVE Program/ADP fallback, OSV advisories and the CWE catalog mapped to the OWASP Top 10.
- Per-value provenance, local cache, offline operation with visible freshness, and preserved conflicts between sources.

**Risk**

- Deterministic, versioned risk engine producing P0–P4 with an explanation, a CVSS-only comparison and the list of data gaps.
- Policies validated and simulated before activation; audited overrides with justification; aggregated indicators per asset and project that never sum CVSS.

**Lifecycle**

- Triage states, owners, comments, bulk actions and full history; partial scans never close findings; regressions reopen them.
- Remediation tasks covering many findings and assets, with evidence and upgrade suggestions that cite their source.
- Fix verification by equivalent coverage, with eight explicit outcomes.
- Comparison of scans, imports and commits.
- SLA policies in calendar or business days; formal risk acceptance with approval and expiry; scoped false-positive decisions.

**Operations and reporting**

- Scheduled routines (sync, recalculation, SLA, expiry, retention, scheduled scans and reports) with an auditable history.
- In-app notifications, signed webhooks and optional SMTP, with deduplication and digests.
- Overview and analytics with daily snapshots that separate real improvement from coverage loss.
- Technical and executive reports in HTML, JSON, CSV and PDF, always with scope, sources, date and limitations.
- CI/CD gate, demo mode with a fictitious organization, vulnerable lab projects, audit trail, RBAC, MFA, backup and restore.

## Interfaces

| Interface | Needs a server | What it is for |
|---|---|---|
| **Web** | yes | React single-page application for daily operation, dashboards, configuration and reports. |
| **CLI — connected mode** | yes | Client of the same API with parity on operational flows (see the [parity table](../../README.md#web-and-cli-parity)): assets, findings, triage, remediation, reports, administration of users and tokens. |
| **CLI — local mode** (`argus scan`) | no | Runs the same scanner adapters on a developer machine or in CI, prints `table`/`json`, writes a `sarif` document (`cyclonedx` once Syft arrives), applies a **severity or KEV gate evaluated locally** (`--fail-on`) and can upload the results bundle to a server. The result is provisional; the official findings are the server's. |
| **CLI — CI gate** (`argus ci`) | yes | Scans like `argus scan`, uploads with a service token and applies the **server risk policy** (P0–P4, new findings only). Without a reachable server it fails with exit code 5 and never passes silently. |
| **CLI — terminal dashboard** (`argus tui`) | yes | Interactive Textual dashboard to browse the overview and triage findings with the keyboard. |

**Operating modes**

- **Demo:** fictitious organization, assets and owners; synthetic reports and own vulnerable lab projects. Demo data enters **through the same services** (real imports and scans) and is marked as demonstration data. It runs on its **own disposable instance** (separate compose project, database and volumes): a reset recreates that instance and never touches operational data or permanent history. The light demo (imports plus a dated snapshot of public intelligence) works offline; real lab scans need the pinned scanner images already present.
- **Operational:** real assets and results from authorized environments. The first functional release works with report import and local code scanning only — **no network scanning**.

## End-to-end flows

These two journeys define what the first functional release must demonstrate. **Starts in** is the interface where a step is executed; **Visible in** is where its result can be checked. Demo data is fictitious and marked; intelligence comes from a dated public snapshot.

The [testing guide](../development/testing.md#end-to-end-evidence) ([issue #13](https://github.com/Buraddomoon/ARGUS/issues/13)) and the automation issues for [web (#287)](https://github.com/Buraddomoon/ARGUS/issues/287) and [CLI (#288)](https://github.com/Buraddomoon/ARGUS/issues/288) use these step IDs.

### Risk-management flow

| ID | Step | Starts in | Visible in |
|---|---|---|---|
| RM-01 | Sign in (no default account; the first administrator comes from the bootstrap command). | web, CLI | web, CLI |
| RM-02 | Configure the organization, a business unit and its scales; register assets with criticality and exposure. | web for the organization (administration is web-only in v1.0); web or CLI for assets | web, CLI |
| RM-03 | Import a Greenbone/OpenVAS XML report. | web, CLI | web, CLI |
| RM-04 | Import a Trivy JSON report. | web, CLI | web, CLI |
| RM-05 | Read the import record: totals, accepted, rejected, pending identity and per-record errors that reconcile with the file. | web, CLI | web, CLI |
| RM-06 | Resolve asset identity: findings attach to assets, and an ambiguous host waits in the identity review queue until it is decided. | web, CLI | web, CLI |
| RM-07 | See normalized findings with the original preserved, and a cross-source correlation proposed for review. | web, CLI | web, CLI |
| RM-08 | Enrich with KEV, EPSS and CVSS (a dated snapshot in demo mode) and see the freshness of each source. | web, CLI | web, CLI |
| RM-09 | Read a priority with its explanation and data gaps (“Why this priority?”). | web, CLI | web, CLI |
| RM-10 | Compare the CVSS-only priority with the contextual priority and the reason for the difference. | web, CLI | web, CLI |
| RM-11 | Create one remediation covering several findings and assign an owner. | web, CLI | web, CLI |
| RM-12 | See the due date computed by the SLA policy. | web, CLI | web, CLI |
| RM-13 | Decide another finding: a risk acceptance with approval and expiry, or a scoped false positive. | web, CLI | web, CLI |
| RM-14 | Apply the fix outside ARGUS — it never changes the analyzed systems — and record it: the remediation moves to pending verification. | outside the product (fix); web, CLI (record) | web, CLI |
| RM-15 | Import a new report: the fixed finding becomes VERIFIED_FIXED with equivalent coverage; a finding whose new execution was partial stays INCONCLUSIVE and one whose tool or scope changed stays COVERAGE_CHANGED. | web, CLI | web, CLI |
| RM-16 | Generate the technical and executive reports and see the trend separate real reduction from coverage loss. | web, CLI | web (charts), CLI (report files and `argus analytics`) |

### AppSec flow

| ID | Step | Starts in | Visible in |
|---|---|---|---|
| AS-01 | Register a project and attach an authorized local lab repository. | web, CLI | web, CLI |
| AS-02 | Configure the analysis: Semgrep, OSV-Scanner and Gitleaks, with limits. | web, CLI | web, CLI |
| AS-03 | Run an isolated scan of a commit and follow its states and logs. | web, CLI | web, CLI |
| AS-04 | See SAST, dependency and secret findings; the secret is masked and its value was never stored. | web, CLI | web, CLI |
| AS-05 | Triage: confirm one finding and mark another as a false positive with evidence and scope. | web, CLI | web, CLI |
| AS-06 | See an upgrade suggestion that cites the fixed version reported by the source. | web, CLI | web, CLI |
| AS-07 | Apply the lab fix script and commit. | outside the product (lab script) | — |
| AS-08 | Scan the new commit: fix verification reports VERIFIED_FIXED for the fixed findings and keeps the others open. | web, CLI | web, CLI |
| AS-09 | Compare the two commits: new, resolved, persistent and inconclusive. | web, CLI | web, CLI |
| AS-10 | Run `argus scan` locally with a severity gate, upload the results bundle and see the server renormalize it into the same project. | CLI (local mode) | CLI, then web |

## Scope

ARGUS is delivered in two versions, through nine [milestones](https://github.com/Buraddomoon/ARGUS/milestones):

- **First functional release** — milestones 1–6: everything the two [end-to-end flows](#end-to-end-flows) need on web and CLI, plus the audit trail, economical CI, correlation, every report import format, policy editing, aggregated risk, notifications and the TUI.
- **v1.0** — milestones 7–9: Trivy and Syft run by ARGUS, SBOM, GitHub, CI gate, GMP read access, the ZAP baseline in the lab, PDF, MFA, hardening, accessibility, English and backup/restore.

| Step | Milestone | Result |
|---|---|---|
| 1 | Platform foundation | one-command local stack, API contract, authentication, roles and audit trail |
| 2 | Inventory and first real scan | assets, projects and a first isolated Semgrep scan |
| 3 | Unified scanning and report import | OSV-Scanner, Gitleaks, correlation, report import and local CLI scanning |
| 4 | Threat intelligence and risk prioritization | KEV, EPSS, NVD/CVE, OSV, CWE and the explainable risk engine |
| 5 | Vulnerability lifecycle | triage, remediation, fix verification, SLA and exceptions |
| 6 | **First functional release** | automation, notifications, dashboards, reports, terminal dashboard and demo mode |
| 7 | Containers, SBOM, GitHub and CI gate | Trivy, Syft, GitHub, CI/CD gate and Greenbone read access |
| 8 | Controlled DAST lab | passive ZAP baseline against an isolated lab application |
| 9 | **v1.0** | PDF, MFA, security review, accessibility, English, backup and restore |

The DAST lab is part of v1.0; each lab target needs its own recorded authorization before any run. See the [release acceptance criteria](../development/testing.md#release-acceptance-criteria) for both versions.

**In scope up to v1.0:** identity, RBAC and audit · organization and units · asset inventory with identity reconciliation · projects and repositories (authorized local and GitHub) · scan engine with isolation · Semgrep CE, OSV-Scanner, Gitleaks, Trivy, Syft, ZAP baseline · Trivy/Greenbone/SARIF/CycloneDX/CSV/JSON import and GMP read access · normalization, fingerprints and correlation · KEV/EPSS/NVD/CVE/OSV/CWE intelligence · explainable versioned risk engine · triage, remediation, verification, comparison · SLA, risk acceptance, false positives · automation and notifications · dashboards, analytics and reports (HTML/JSON/CSV/PDF) · SBOM · CI/CD gate · complete CLI and TUI · demo mode and lab · documentation and tests.

**Known limitations of v1.0**

- One organization per instance; no multi-tenancy and no high availability.
- DAST is only a passive baseline against the isolated lab app; GMP only reads reports from a Greenbone instance that already exists.
- The CLI on Windows is best effort, in connected mode.
- Performance targets are initial and were not measured during planning. Measure them with the [performance protocol](../development/testing.md#performance-protocol).
- Enrichment depends on public sources; without them ARGUS works on the last valid copy and shows its date.

**Out of scope for v1.0**

- Triggering network scans (ARGUS imports Greenbone results and reads reports over GMP; it never creates scan tasks).
- Active or intrusive DAST — only baseline/passive against an authorized lab target.
- Upgrading dependencies, applying patches, changing firewalls or touching any production system.
- Multi-tenant SaaS, billing, high availability.
- AI/LLM features — never a requirement; an optional future.
- CodeQL/GitHub Advanced Security or any paid API as a requirement.
- Keeping a full copy of analyzed code beyond what the analysis needs.

**Future (after v1.0, extension points only):** more scanners and sources · ticketing systems · CMDB · EDR · optional integrations with other tools · advanced build-blocking policies · attack-path and dependency-graph prioritization · authorized automatic inventory · patch management · advanced supply chain · AI assistance with human review · GitHub App · multi-workspace.

**Prioritized languages:** Python, JavaScript, TypeScript, Java and C#. Support is declared **by real capability** (SAST with available rules, SCA with supported lockfiles, language-independent secret detection) — never “full support” just because a scanner reads some files.

## Roles

The Owner scope was approved on 16 December 2026. See [issue #32](https://github.com/Buraddomoon/ARGUS/issues/32), which records the decision for [ADR-018](../architecture/decisions/README.md#adr-018).

| Role | Can |
|---|---|
| **Administrator** | Users, roles, tokens, integrations, scanners, policies (risk, SLA, retention), audit, and everything an Analyst can do. |
| **Security Analyst** | Authorized scans and imports, triage, priority adjustment with justification, remediation, exception requests, reports. |
| **Owner** (developer / asset owner) | See projects and assets assigned to them individually. An Owner can see the whole business unit only if registered as an owner of that unit. Receive tasks, update remediation, add evidence, and request scans and exceptions. A remediation that spans assets of several owners shows each owner only the assets in their scope. |
| **Viewer** | Read what they are allowed to see. |
| **Risk approver** permission | Granted explicitly (not a role): approve or reject risk acceptance. |
| **Service account** (CI) | Token with minimal scopes: upload results, query the gate. |

## Glossary

The terms follow the life of a problem in the [worked example](../../README.md#how-argus-works).

| Term | Definition |
|---|---|
| Asset | Anything that can have findings: server, VM, workstation, application, database, container, image, service, network device, repository, component. The universal risk anchor. |
| Project | An application asset with AppSec context: repositories, analysis configuration, history per commit. |
| Vulnerability | A known catalog definition (CVE, GHSA, OSV ID), independent of any asset. |
| Observation | A normalized record from one scanner execution or import, with the original data preserved. |
| Observation time | When a source saw something (`observed_at`), distinct from when ARGUS received and processed it; recency and trends use it. |
| Identity review | The queue where an observation with an ambiguous asset waits for a human decision before it becomes part of a finding. |
| Finding | The occurrence of a problem on a specific asset/component/location; aggregates observations from several sources. |
| Evidence | Material that supports a finding or a fix. |
| Coverage | What an execution really analyzed: tool, version, rules/database, scope, status. |
| Severity | How serious a problem is in itself: the CVSS given by a source or, when there is none, the normalized severity (critical, high, medium, low, info). It does not depend on where the problem occurs. |
| Risk assessment | Versioned engine output: P0–P4 priority, factors, explanation and data gaps. |
| Priority | P0 (Emergency) to P4 (Low): the urgency of one finding, computed by the risk engine from severity, threat and context. |
| Remediation | A fix task that can cover several findings and assets. |
| Verification | A before/after comparison with equivalent coverage. |
| Risk acceptance | A formal exception with justification, approver and expiry. |
| False positive | A finding reviewed as incorrect, with reason and evidence. |
| SLA | A configurable internal due date derived from a policy. |
