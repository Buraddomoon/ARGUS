# ARGUS

**Automated Risk Grading and Unified Scanner — A.R.G.U.S.**

ARGUS is a self-hosted, open source (AGPL-3.0) platform for **Application Security** and **risk-based Vulnerability Management**. It gathers security findings from real scanners and from the reports of other tools, tells which ones matter most for the organization — and why — and follows each fix until there is evidence that it worked. **One backend** serves **two interfaces**: a **web application** and a **command-line interface** (`argus`), which also has a terminal dashboard.

## Status

> **Planning complete, implementation not started — nothing runs yet.** This page describes the product being built: what it does, how it is designed and why. Commands show the target interface.

Today the repository holds documentation and contribution templates. This README is the complete product specification while the project is being built. The work is planned in the [issues](https://github.com/Buraddomoon/ARGUS/issues), grouped in nine [milestones](https://github.com/Buraddomoon/ARGUS/milestones) that lead to two versions: a first functional release and v1.0 (see [Scope](#scope)).

## Getting started with the project

New here? Read in this order — about 15 minutes before choosing a first issue:

1. **The product:** [Why ARGUS](#why-argus), [How ARGUS works](#how-argus-works) and [Core concepts](#core-concepts).
2. **What is built when:** [Scope](#scope) shows the milestones and what belongs to the first functional release and to v1.0. The milestone of an issue tells which version it belongs to.
3. **Your area:** follow the reading path for your profile in [Documentation](#documentation).
4. **Your first contribution:** an issue is available when every issue it is **blocked by** is closed; the issue pinned at the top of the [issue list](https://github.com/Buraddomoon/ARGUS/issues) gives one valid order of work. [CONTRIBUTING.md](CONTRIBUTING.md) explains how to choose an issue and how to deliver it.
5. **The details of an issue:** each issue cites the journey steps (`RM-*`, `AS-*`), requirements (`RF-*`, `RNF-*`) and architecture decisions (`ADR-*`) it touches. Find them in [End-to-end flows](#end-to-end-flows), [Requirements](#requirements) and [Architecture decisions](#architecture-decisions); [How the references connect](#how-the-references-connect) shows an example.

## Contents

- **The product:** [Why ARGUS](#why-argus) · [How ARGUS works](#how-argus-works) · [Scope](#scope) · [Roles](#roles) · [Core concepts](#core-concepts) · [Features](#features) · [Interfaces](#interfaces) · [End-to-end flows](#end-to-end-flows) · [Requirements](#requirements)
- **The design:** [Architecture at a glance](#architecture-at-a-glance) · [Architecture](#architecture) · [Data model](#data-model) · [Risk prioritization](#risk-prioritization) · [Security model](#security-model) · [Architecture decisions](#architecture-decisions) · [Technology stack](#technology-stack)
- **The interfaces in detail:** [REST API](#rest-api) · [CLI](#cli) · [Web application](#web-application)
- **Running and testing:** [Planned quick start](#planned-quick-start) · [Quality and testing](#quality-and-testing)
- **The project:** [Documentation](#documentation) · [Contributing](#contributing) · [License and responsible use](#license-and-responsible-use)

## Why ARGUS

The name describes its two halves:

| Part | Responsibility |
|---|---|
| **Unified Scanner** | Run real scanners over authorized code, images and lab applications, each one isolated: static analysis (SAST), dependencies (SCA), secrets, containers and configuration, SBOM and a passive DAST baseline. |
| **Automated Risk Grading** | Take in its own results and the reports of other tools, normalize and correlate them, enrich them with public threat intelligence, prioritize them with an explainable deterministic engine and follow remediation, SLA, exceptions and fix verification. |

The tools and sources behind each part are listed in [Features](#features) and [Technology stack](#technology-stack).

**ARGUS is not just another scanner.** It turns technical detections into traceable decisions:

```text
Ingestion → Normalization → Correlation → Context → Prioritization → Remediation → Verification → Reporting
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

## How ARGUS works

A fictitious example follows one problem from detection to the proof of its fix. Each term in bold is explained in [Core concepts](#core-concepts).

*Shop Co.* registers its online store as an application **asset** — criticality high, exposed to the internet, in production — and gives it AppSec context as the **project** `shop-web`, with its Git repository attached.

1. **Detect.** A scan of commit `a1b2c3d` runs OSV-Scanner over the repository. It reports that the lockfile uses `example-lib` 1.2.0, affected by a known **vulnerability** — a CVE in the public catalog, fixed in version 1.2.3. That record from the scanner is an **observation**.
2. **Normalize and correlate.** ARGUS normalizes the observation, computes its fingerprint and records a **finding**: *`example-lib` 1.2.0 is vulnerable in the `shop-web` repository*. When a later scan reports it again, the new observation joins the same finding instead of creating a duplicate.
3. **Prioritize.** Enrichment adds the CVSS score (high **severity**) and the EPSS probability; CISA KEV does not list the CVE. The **risk assessment** combines this with the context of the store and gives a **priority** — P1, say — together with the factors that produced it and the data that was missing.
4. **Fix.** An analyst opens a **remediation**, *Upgrade `example-lib` to 1.2.3*, which can cover this and other findings, and assigns it to the owner of the store; the SLA policy sets the due date. The developer upgrades the library in the repository — outside ARGUS, which never changes the systems it analyzes — and records the fix: the remediation now waits for verification.
5. **Verify.** The next scan with **equivalent coverage** (same asset, tool, scope and a successful run) no longer observes the finding, so the **verification** result is VERIFIED_FIXED. Had that scan been partial, the result would be INCONCLUSIVE and the finding would stay open.
6. **Report.** Dashboards and reports count the finding as fixed: a real reduction, not a drop in coverage.

The same vulnerability in an internal lab tool, neither exposed nor critical, would have the same severity and a lower priority. That difference is what ARGUS is for.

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

The DAST lab is part of v1.0; each lab target needs its own recorded authorization before any run. The criteria of both versions are in [Quality and testing](#quality-and-testing).

**In scope up to v1.0:** identity, RBAC and audit · organization and units · asset inventory with identity reconciliation · projects and repositories (authorized local and GitHub) · scan engine with isolation · Semgrep CE, OSV-Scanner, Gitleaks, Trivy, Syft, ZAP baseline · Trivy/Greenbone/SARIF/CycloneDX/CSV/JSON import and GMP read access · normalization, fingerprints and correlation · KEV/EPSS/NVD/CVE/OSV/CWE intelligence · explainable versioned risk engine · triage, remediation, verification, comparison · SLA, risk acceptance, false positives · automation and notifications · dashboards, analytics and reports (HTML/JSON/CSV/PDF) · SBOM · CI/CD gate · complete CLI and TUI · demo mode and lab · documentation and tests.

**Known limitations of v1.0**
- One organization per instance; no multi-tenancy and no high availability.
- DAST is only a passive baseline against the isolated lab app; GMP only reads reports from a Greenbone instance that already exists.
- The CLI on Windows is best effort, in connected mode.
- Performance targets are initial and were not measured during planning; they are measured with the protocol in [Quality and testing](#quality-and-testing).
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

| Role | Can |
|---|---|
| **Administrator** | Users, roles, tokens, integrations, scanners, policies (risk, SLA, retention), audit, and everything an Analyst can do. |
| **Security Analyst** | Authorized scans and imports, triage, priority adjustment with justification, remediation, exception requests, reports. |
| **Owner** (developer / asset owner) | See projects and assets assigned to them individually and, when registered as an owner of a business unit, everything in that unit; receive tasks, update remediation, add evidence, request scans and exceptions. A remediation that spans assets of several owners shows each owner only the assets in their scope. |
| **Viewer** | Read what they are allowed to see. |
| **Risk approver** permission | Granted explicitly (not a role): approve or reject risk acceptance. |
| **Service account** (CI) | Token with minimal scopes: upload results, query the gate. |

## Core concepts

ARGUS separates ideas that are often mixed up: the vulnerability in the public catalog and the finding on one asset, the severity of a problem and the priority of fixing it, a fix being recorded and a fix being proven. [How ARGUS works](#how-argus-works) shows them together in one example.

### Severity and priority

**Severity** is technical: how serious a problem is in itself, given by the CVSS of a source or, when there is none (SAST, secrets, most DAST), by the normalized severity. It is the same wherever the problem occurs.

**Priority** (P0 Emergency … P4 Low) is computed by the risk engine for one finding: severity combined with threat (CISA KEV, EPSS, known exploitation) and with the context of the asset (criticality, exposure, environment, impact, compensating controls, fix availability, detection confidence and service context). Two findings with the same severity can therefore have different priorities. The details are in [Risk prioritization](#risk-prioritization).

- **Missing information is never zero.** An input is `unknown` (no source has the data), `unavailable` (a source exists but could not be read, or its copy is past the freshness limit) or `not_applicable` (the factor does not apply, such as CVSS for a secret). A missing input never lowers a priority and is listed as a data gap in the explanation.
- **Computed and effective priority.** An analyst can override a priority with a justification: the override changes the effective priority, the computed assessment stays, and both are shown.
- **Development priority is something else.** The `priority:P0`–`P2` labels on this repository's issues order the development work; they are unrelated to the P0–P4 risk priority of a finding.

The states of scans, findings and remediations and the eight verification outcomes are listed in [Scan state machine](#scan-state-machine), [Finding and remediation states](#finding-and-remediation-states) and [Verification outcomes](#verification-outcomes).

### Glossary

The terms follow the life of a problem, in the order of the example.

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
| **CLI — connected mode** | yes | Client of the same API with parity on operational flows (see the [parity table](#web-and-cli-parity)): assets, findings, triage, remediation, reports, administration of users and tokens. |
| **CLI — local mode** (`argus scan`) | no | Runs the same scanner adapters on a developer machine or in CI, prints `table`/`json`, writes a `sarif` document (`cyclonedx` once Syft arrives), applies a **severity or KEV gate evaluated locally** (`--fail-on`) and can upload the results bundle to a server. The result is provisional; the official findings are the server's. |
| **CLI — CI gate** (`argus ci`) | yes | Scans like `argus scan`, uploads with a service token and applies the **server risk policy** (P0–P4, new findings only). Without a reachable server it fails with exit code 5 and never passes silently. |
| **CLI — terminal dashboard** (`argus tui`) | yes | Interactive Textual dashboard to browse the overview and triage findings with the keyboard. |

**Operating modes**
- **Demo:** fictitious organization, assets and owners; synthetic reports and own vulnerable lab projects. Demo data enters **through the same services** (real imports and scans) and is marked as demonstration data. It runs on its **own disposable instance** (separate compose project, database and volumes): a reset recreates that instance and never touches operational data or permanent history. The light demo (imports plus a dated snapshot of public intelligence) works offline; real lab scans need the pinned scanner images already present.
- **Operational:** real assets and results from authorized environments. The first functional release works with report import and local code scanning only — **no network scanning**.

## End-to-end flows

These two journeys define what the first functional release must demonstrate. **Starts in** is the interface where a step is executed; **Visible in** is where its result can be checked. Demo data is fictitious and marked; intelligence comes from a dated public snapshot.

**Risk-management flow**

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

**AppSec flow**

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

## Requirements

Requirement IDs are stable: `RF-*` are functional, `RNF-*` non-functional, and the middle part names the area (`RF-VER-*` is verification). The issues that implement or verify a requirement cite its ID, so searching the [issues](https://github.com/Buraddomoon/ARGUS/issues) for an ID finds the work behind it.

### How the references connect

Journey steps, requirements, decisions and issues describe the same behavior from different angles. Fix verification, for example:

| Reference | What it gives |
|---|---|
| `RM-15` in [End-to-end flows](#end-to-end-flows) | The step of the journey: after a new report, the fixed finding becomes VERIFIED_FIXED with equivalent coverage. |
| `RF-VER-01` below | The verifiable requirement: verify a fix by comparing before/after observations with equivalent coverage. |
| `RF-VM-04` below | A rule the feature must respect: disappearing from a partial or failed scan never closes a finding. |
| `ADR-016` in [Architecture decisions](#architecture-decisions) | The design decision: linked finding and remediation states, and verification by equivalent coverage. |
| The issues that cite `RF-VER-01` | The work that builds the feature and the acceptance that proves it. |

### Functional requirements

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
| `RF-CLI-02` | Parity with the web on operational flows (see the [parity table](#web-and-cli-parity)). |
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

### Non-functional requirements

Numeric targets are initial and can be revised through an ADR. **Evidence** says how each target is proven.

**Security**

| ID | Requirement | Evidence |
|---|---|---|
| `RNF-SEC-01` | Passwords with Argon2id; rate limiting and progressive lockout at login; no user enumeration. | Authentication criteria checked in one report per interface. |
| `RNF-SEC-02` | Session: HttpOnly, Secure, SameSite=Strict cookie, rotation at login, CSRF token on write methods. | Session lifetimes and the refusal of writes without CSRF recorded. |
| `RNF-SEC-03` | Opaque tokens stored as hashes, with scope and expiry; never logged. | Validity and revocation of personal and service tokens shown; tokens absent from logs. |
| `RNF-SEC-04` | Backend authorization on every route (deny by default), including IDOR protection, covered by a matrix test. | Matrix coverage published per route, role and scope. |
| `RNF-SEC-05` | Strict input validation (Pydantic), parameterized ORM, no SQL built from strings. | Input contracts and persistence conventions reviewed in every module. |
| `RNF-SEC-06` | Never use a shell: processes with list arguments and an allowlist of tools/flags; paths validated by realpath inside the root, no symlink escape. | Execution and reading rules demonstrated per mode. |
| `RNF-SEC-07` | Uploads: size limit, content-based type, XML through defusedxml (XXE, billion laughs), archives with limits on entries, compression ratio and paths (zip slip), streaming processing. | Limits per format and the result of the abuse tests recorded. |
| `RNF-SEC-08` | SSRF: egress only through one egress guard and an allowlist (intelligence sources, GitHub, registered webhooks, the configured SMTP and GMP hosts, scanner database and image downloads), DNS resolved and validated, no redirect outside. | Allowed destinations documented per integration, including SMTP, GMP and scanner database downloads. |
| `RNF-SEC-09` | XSS: React escaping, `dangerouslySetInnerHTML` forbidden, sanitized Markdown, strict CSP, autoescaped HTML reports; scanner messages treated as untrusted text. | The same rendering policy verified on every output. |
| `RNF-SEC-10` | CSV injection: cells starting with `= + - @ \t \r` neutralized in every export. | One shared test suite applied to every tabular export. |
| `RNF-SEC-11` | Integration credentials encrypted (AES-256-GCM) with the key outside the database and documented rotation; an old key version is kept, disabled for writing, until the backups encrypted with it expire. | Rotation procedure and recovery result recorded. |
| `RNF-SEC-12` | Detected secrets never persisted: HMAC for deduplication, masked preview, absent from logs, reports and notifications. | The canary test repeated on the inputs and outputs of each delivery. |
| `RNF-SEC-13` | Scanner isolation: ephemeral containers without network (except the DAST lab), read-only root, non-root user, `cap-drop ALL`, `no-new-privileges`, limits on CPU, memory, processes, time and output size; no ARGUS secret inside the sandbox; no container socket in an exposed service. | Exceptions and guarantees stated per environment, local mode included. |
| `RNF-SEC-14` | The analyzed repository is untrusted: never run build, install, hooks, submodules or LFS filters; analysis over a commit snapshot. | Revision reproducibility and the limit of included content proven. |
| `RNF-SEC-15` | Scanner output and imported reports are untrusted: size limit, schema validation, tolerant parsing, field truncation. | Discard, truncation and partial-coverage rules recorded per reader. |
| `RNF-SEC-16` | Security headers (CSP, HSTS with TLS, nosniff, Referrer-Policy, frame-ancestors none) and CORS restricted to the web origin. | Published configuration compared with the intended policy. |
| `RNF-SEC-17` | Rate limiting per IP, user and token on authentication, upload and expensive endpoints. | Limits and expected responses defined for expensive operations, not only login. |
| `RNF-SEC-18` | Structured logs without PII or secrets (redaction by key and pattern). | Audit fields kept apart from telemetry; examples of each category verified. |
| `RNF-SEC-19` | Supply chain of ARGUS itself: locked dependencies, images by digest, signature/checksum verification, GitHub Actions pinned by SHA, scanning of its own repository. | Resolved versions, provenance evidence and review tied to the same artifact. |
| `RNF-SEC-20` | No code, secret or finding sent to external services; external lookups only with public identifiers (CVE, PURL). | What may leave per channel enumerated; external notifications reconciled with the data policy. |

**Privacy, quality, operations, performance, usability, portability and license**

| ID | Requirement | Evidence |
|---|---|---|
| `RNF-PRIV-01` | Data minimization and configurable retention; demo data always fictitious. | Retention per data class, preserved history and demo isolation demonstrated. |
| `RNF-QUA-01` | Static typing: mypy strict for Python and strict TypeScript. | The strict configuration covers every planned package. |
| `RNF-QUA-02` | Minimum coverage: `packages/core` ≥ 90%, server ≥ 80% (line coverage from coverage.py with branch measurement on, per package); the risk engine has 100% of rules covered by a case table. | Coverage report per package and the risk case table. |
| `RNF-QUA-03` | Lint and formatting (ruff, ESLint, Prettier) block CI. | CI fails on each mandatory format and lint check. |
| `RNF-QUA-04` | Reviewable Alembic migrations, reversible when possible. | Migration from scratch, upgrade from the previous version and declared reversibility reviewed. |
| `RNF-OPS-01` | Starts with `docker compose` on a development machine (16 GB RAM); demo mode without heavy scanners. | Machine capacity, active services and peak usage of the light mode recorded. |
| `RNF-OPS-02` | Configuration through the environment (12-factor), complete `.env.example`, secrets through variables or files. | Clean install from `.env.example` with the documented minimal configuration. |
| `RNF-OPS-03` | Health checks (liveness/readiness) for API, database, Redis, workers and runner; Prometheus metrics; JSON logs with `request_id`/`job_id`. | Essential and optional components measured, including an unavailable runner. |
| `RNF-OPS-04` | A failing external source never takes the product down; the last data is shown with its date. | A source unavailable before and after its first valid sync shown differently. |
| `RNF-OPS-05` | Timestamps in UTC in the database; displayed in the user's time zone. | UTC round trip and display in the chosen time zones proven. |
| `RNF-PERF-01` | Paginated finding listing with p95 < 500 ms for 100k findings (initial target): first and middle pages, real default sort, Owner permissions, combined filters and a concurrent recalculation. | Measurement following the performance protocol. |
| `RNF-PERF-02` | Import of 50k records in < 2 min, measured from the end of the upload to the final import record, with worker peak memory ≤ 512 MiB (streaming). | Measurement following the performance protocol, with peak memory. |
| `RNF-PERF-03` | Scan of the lab projects (≤ 50k lines) with Semgrep, OSV-Scanner and Gitleaks in < 5 min on a warm cache (images pulled, scanner databases synced); the cold run is recorded separately. | Cold and warm runs measured separately, following the protocol. |
| `RNF-UX-01` | Brazilian Portuguese by default with an i18n structure; English complete before v1.0. | pt-BR by default, switch to English and missing keys checked. |
| `RNF-UX-02` | WCAG 2.2 AA accessibility on the main pages. | Automated checks plus a manual review of navigation, reading and contrast. |
| `RNF-UX-03` | Responsive: usable from 360 px, optimized for ≥ 1280 px. | List of pages verified at 360 px and from 1280 px. |
| `RNF-UX-04` | Empty, loading and error states on every screen; never a made-up number. | Empty, loading, partial and error states verified per screen. |
| `RNF-CLI-01` | CLI on Linux and macOS; Windows best effort in connected mode. | Installation results kept per system; Windows limits declared. |
| `RNF-LIC-01` | Dependencies compatible with AGPL-3.0; Semgrep Registry rules never redistributed. | Inventory actually redistributed, its origin and the license review evidence. |

## Architecture at a glance

- **One backend:** a FastAPI modular monolith with PostgreSQL, Redis/RQ workers and a scheduler, all from one Python package.
- **Isolated execution:** a runner without database access starts each scanner in an ephemeral container without network, over a read-only snapshot of an authorized commit.
- **Two clients, one contract:** the React web app and the `argus` CLI are generated from the same OpenAPI; the CLI can also scan locally without a server.
- **Explainable risk:** a pure, versioned engine computes P0–P4 with factors and data gaps; side effects leave through a transactional outbox.

Figures and details: [Architecture](#architecture), [Data model](#data-model) and [Risk prioritization](#risk-prioritization).

## Architecture

Style: a **modular monolith** in Python with **workers** for heavy work, an **isolated runner** that executes scanners, and two clients (web and CLI) over the same OpenAPI contract.

### Context

```mermaid
flowchart LR
  subgraph People
    ADM[Administrator]
    ANA[Analyst]
    OWN[Owner]
    VIE[Viewer]
  end
  CI[CI/CD pipeline]
  ARGUS((ARGUS))
  ADM & ANA & OWN & VIE -->|Web / CLI| ARGUS
  CI -->|CLI + service token| ARGUS
  ARGUS -->|public feeds| INTEL[(CISA KEV · FIRST EPSS · NVD · CVE Program · OSV · CWE)]
  ARGUS -->|read-only, least privilege| GH[GitHub]
  ARGUS -->|read-only GMP| GB[Greenbone/OpenVAS]
  ARGUS -->|reads snapshots| REPO[(Authorized local repositories)]
  ARGUS -->|passive baseline| LAB[Lab web app]
  ARGUS -->|notifies| OUT[Webhook / SMTP]
```

### Containers

```mermaid
flowchart TB
  subgraph edge[edge network]
    WEB[web: Caddy serving the React SPA + /api proxy]
  end
  subgraph backend[backend network]
    API[api: FastAPI]
    WRK[worker: RQ — scans, imports, intel, risk, notify, reports, default]
    CRON[cron: rq cron]
    PG[(PostgreSQL)]
    RD[(Redis)]
  end
  subgraph sandbox[sandbox network]
    RUN[runner: RQ sandbox queue — no database access]
  end
  ENG[[rootless container engine]]
  SC1[[ephemeral scanner --network none]]
  CLI[argus CLI] -->|HTTPS + token| WEB
  WEB -->|proxy on backend| API
  API --> PG & RD
  WRK --> PG & RD
  CRON --> RD
  RUN -->|Redis only| RD
  RUN --> ENG --> SC1
  VOLW[(workspaces volume)] --- WRK & RUN & SC1
  VOLD[(read-only scanner-db volume)] --- SC1
```

- `api`, `worker`, `cron` and `runner` are **the same Python package** (`argus_server`) with different entrypoints.
- Network membership: `web` joins `edge` and `backend` (it proxies `/api` to `api`); `redis` joins `backend` and `sandbox`; `runner` joins only `sandbox` and reaches nothing but Redis. The `worker` consumes the `scans` queue (preparation, parsing, normalization, correlation) and enqueues one job per tool on `sandbox`.
- The `runner` only receives the job specification and paths in the workspace volume; it has no database credential and no application secret.
- Compose profiles: `core` (web, api, worker, cron, postgres, redis), `scan` (runner + scanner images), `dast` (ZAP + lab web app on an internal network without egress), `dev` (Mailpit, webhook receiver).

### Monorepo layout

```text
argus/
├── apps/
│   ├── server/   argus_server — FastAPI, SQLAlchemy, Alembic, services, RQ jobs, entrypoints api/worker/runner/cron
│   ├── web/      React + TypeScript SPA
│   └── cli/      argus_cli — Typer, Rich, Textual, client generated from the OpenAPI
├── packages/
│   ├── core/     argus_core — pure domain, no I/O: normalized schema, severity, fingerprints,
│   │             correlation keys, risk engine, SLA calculation, verification, results bundle format
│   └── scanners/ argus_scanners — ScannerAdapter, FindingImporter, executors (container/native), workspace preparation
├── scanners/     scanner image Dockerfiles (pinned versions and digests)
├── demo/         fictitious organization, synthetic reports, lab projects, DAST web app
├── fixtures/     real scanner outputs (with tool version) for parser tests
├── infra/        compose, Caddy, Postgres/Redis configuration
├── scripts/      development and maintenance scripts
├── docs/         documentation
└── .github/      CI workflows and templates
```

`packages/core` and `packages/scanners` are used by the server **and** by the local CLI, so normalization is the same everywhere — but the server always renormalizes what it receives.

### Server modules

Each module has `domain` (or uses `argus_core`), `service` (use cases), `repository` (SQLAlchemy), `api` (router + schemas) and `jobs`. Modules only talk through services; no module reads or writes another module's tables, and an architecture test enforces it in CI. The application service that handles a request or job opens and commits the transaction; the module services it calls join that transaction and never commit on their own. Cross-module reads are **batched** (`get_many(ids)`), never one call per row; when a screen still needs data from several modules at scale, one module owns a read projection with a documented refresh, an accepted lag shown to the reader, and a rebuild command; only the owning module's consumer updates it from outbox events. Side effects (notify, recalculate risk, verify) leave through a **transactional outbox** of domain events: the event is written in the same transaction as the change, delivered at least once to each consumer, which records the event id it applied, so a repeated delivery has exactly one observable effect per consumer.

| Module | Responsibility |
|---|---|
| identity | users, roles, permissions, sessions, tokens, MFA |
| audit | insert-only trail |
| organization | organization, units, scales |
| assets | assets, identifiers, observations, relations, reconciliation (AssetResolver) |
| projects | projects, repositories (local/GitHub RepositoryProvider), revisions, analysis configuration, rule packs |
| scans | orchestration, states, ScannerExecution, raw artifacts, logs |
| imports | upload, detection, mapping, ImportJob, per-record errors |
| findings | observations, findings, evidence, fingerprints, correlation |
| intel | vulnerability catalog, KEV, EPSS, NVD/CVE, OSV, CWE, sync runs |
| risk | policies, assessments, overrides, aggregates |
| remediation | remediations, evidence, suggestions |
| verification | coverage, verification, comparison |
| sla | policies, clocks, calendar, due-date changes |
| exceptions | risk acceptance, false positives |
| automation | schedules, runs |
| notifications | rules, notifications, deliveries |
| reports / analytics | reports, snapshots, indicators |
| sbom | SBOMs, components, diffs |
| dast | authorized targets, runs |
| integrations | GitHub, GMP, SMTP, webhooks, encrypted credentials |

### Contracts

| Contract | Role |
|---|---|
| `ScannerAdapter` | `build_spec(target, config) -> ExecutionSpec` (image, fixed argv, mounts, network policy, limits, outputs); `parse(outputs) -> Iterator[Observation]`; `coverage(outputs) -> Coverage`; `version` |
| `ScanExecutor` | `run(spec) -> ExecutionResult` — `ContainerExecutor` (server and CLI) and `NativeExecutor` (CLI local mode only) |
| `FindingImporter` | `detect(sample) -> confidence`; `parse(stream, mapping) -> Iterator[Observation \| RecordError]` |
| `FindingNormalizer` | raw data → normalized observation (severity, identifiers, location) |
| `AssetResolver` | identifiers → asset (`exact`, `probable`, `ambiguous`, `new`) |
| `RepositoryProvider` | `resolve(ref)`, `list_commits`, `snapshot(commit, destination)` — local and GitHub |
| `IntelligenceProvider` | `sync(window)`, `lookup(ids)`, `freshness`, `availability` and the edition of the data returned — KEV, EPSS, NVD, CVE, OSV, CWE |
| `RiskScoringEngine` | `evaluate(inputs, policy) -> Assessment` (deterministic, pure) |
| `RemediationService` | lifecycle, links, suggestions |
| `NotificationProvider` | `send(notification)` — in-app, webhook, SMTP |
| `ReportExporter` | `render(data, format)` — HTML, JSON, CSV, PDF |
| `EgressGuard` | the only outbound path of the server, per protocol: `request(purpose, method, url)` for HTTP(S) and `connect(purpose, host, port)` for TLS connections (SMTP, GMP); allowlist per purpose, DNS resolved once and pinned, private and metadata ranges blocked, redirects kept in scope; DAST adds its own lab policy on top |
| `OutboxPublisher` | `publish(event)` inside the caller's transaction; the dispatcher records delivery per event and consumer, retries only the consumers that failed, and each consumer is idempotent by event id |
| `RoutineCatalog` | `register(routine)` — each module declares its routines in code (name, default schedule, timeout, retry). The `Schedule` table stores the agenda and `AutomationRun` the run history; `rq cron`, fed by the table, is the only trigger. |

### Data pipeline

```mermaid
flowchart LR
  S1[Scanner execution] --> MIN
  S2[Report import] --> MIN
  S3[CLI results bundle] --> MIN
  MIN[Minimization: secret values replaced by HMAC + mask before anything is stored] --> RAW
  RAW[Raw artifact: hash, size limit, retention] --> P[Parser / Importer]
  P --> OBS[Normalized observation + original]
  OBS --> AR[AssetResolver]
  AR -->|ambiguous| REV[Identity review: the observation waits, no finding yet]
  REV -->|decided| FP
  AR -->|exact, probable or new| FP[Fingerprint]
  FP --> COR[Correlation → Finding]
  COR --> INT[Enrichment: catalog, KEV, EPSS, CVSS]
  INT --> RSK[Versioned risk assessment]
  RSK --> SLA[SLA clock]
  COR --> VER[Fix verification by coverage]
  RSK & SLA & VER --> OUTBOX[(Outbox)] --> NTF[Notifications / Snapshots / Reports]
```

### Scan execution

```mermaid
sequenceDiagram
  participant U as Web/CLI
  participant A as api
  participant W as worker
  participant R as runner
  participant C as scanner container
  U->>A: POST /api/v1/scans (Idempotency-Key)
  A->>A: CREATED → QUEUED (audited)
  A->>W: enqueue prepare (scans queue, through the outbox)
  W->>W: PREPARING: git archive snapshot of the commit into the workspace
  W->>R: enqueue one job per tool (sandbox queue)
  R->>C: RUNNING: --network none, read-only, non-root, limits
  C-->>R: output in workspace/out (size-limited)
  R-->>W: status, duration, exit code, version (job result in Redis, the runner never touches the database)
  W->>W: records the tool execution and its cleanup
  W->>W: PARSING → NORMALIZING → CORRELATING
  W->>A: COMPLETED / PARTIAL_SUCCESS / FAILED / TIMED_OUT
  W->>W: workspace cleanup, raw output kept as an artifact with retention
```

The request that creates a scan writes the scan and an outbox event in one transaction; if a process stops between the database write and the enqueue, the dispatcher enqueues it again, and every job is idempotent by scan and stage.

### Scan state machine

```mermaid
stateDiagram-v2
  [*] --> CREATED
  CREATED --> QUEUED
  QUEUED --> PREPARING
  PREPARING --> RUNNING
  RUNNING --> PARSING
  PARSING --> NORMALIZING
  NORMALIZING --> CORRELATING
  CORRELATING --> COMPLETED
  CORRELATING --> PARTIAL_SUCCESS
  QUEUED --> CANCELLED
  PREPARING --> CANCELLED
  RUNNING --> CANCELLED
  PARSING --> CANCELLED
  NORMALIZING --> CANCELLED
  PREPARING --> FAILED
  RUNNING --> FAILED
  PARSING --> FAILED
  NORMALIZING --> FAILED
  CORRELATING --> FAILED
  PREPARING --> TIMED_OUT
  RUNNING --> TIMED_OUT
```

**Scan states**
- **Late cancellation:** a cancel request is honored in any state before CORRELATING; once correlation starts writing findings the scan runs to its end and the request is answered with `409` and the final state. Repeating a cancel request is idempotent.
- **Partial and total failure:** PARTIAL_SUCCESS when at least one tool succeeded and another failed or timed out; FAILED when every tool failed or when normalization or correlation failed. TIMED_OUT is reserved for the scan-level deadline; a single tool that times out is recorded on its `ScannerExecution`.

### Finding and remediation states

| Object | States |
|---|---|
| Finding | NEW, CONFIRMED, IN_PROGRESS, FIXED_PENDING_VERIFICATION, VERIFIED_FIXED, FALSE_POSITIVE, ACCEPTED_RISK, REOPENED |
| Remediation | OPEN, TRIAGED, ASSIGNED, IN_PROGRESS, MITIGATION_APPLIED, PENDING_VERIFICATION, VERIFIED_FIXED, ACCEPTED_RISK, FALSE_POSITIVE, REOPENED |

Remediation changes propagate to linked findings through documented rules. A remediation closes when every linked finding is VERIFIED_FIXED, ACCEPTED_RISK or FALSE_POSITIVE; its final state is VERIFIED_FIXED if any finding was verified fixed, otherwise ACCEPTED_RISK if any was accepted, otherwise FALSE_POSITIVE, and each finding keeps its own outcome.

### Verification outcomes

A fix is VERIFIED_FIXED only when an execution with equivalent coverage (same asset, tool, scope and success) no longer observes the finding. The decision belongs to the **reassessing execution**: the most recent execution covering the finding's scope whose observed time is after the fix was recorded (the remediation reached MITIGATION_APPLIED or the fix commit); older executions never decide. The eight outcomes are checked in this order, and the first match wins:

| Order | Outcome | Condition | Consequence |
|---|---|---|---|
| 1 | NEEDS_MANUAL_REVIEW | A manual validation and the automatic result disagree. | A person decides: an automatic result never silently overwrites a manual decision. |
| 2 | STILL_PRESENT | The reassessing execution observed the fingerprint, even if it was partial. | The fix did not remove the finding; it is not marked fixed. |
| 3 | SCAN_FAILED | The reassessing execution failed. | Nothing is concluded; the finding is not marked fixed. |
| 4 | COVERAGE_CHANGED | Tool, version, rules/database or scope are not equivalent; unknown counts as not equivalent. | The absence proves nothing; the finding is not marked fixed. |
| 5 | NEW_RELATED | A related fingerprint appeared. | The problem may have moved (a renamed file, for example); the finding is not marked fixed. |
| 6 | INCONCLUSIVE | The execution was partial for this scope. | Disappearing from a partial execution never changes the status (`RF-VM-04`). |
| 7 | NOT_REASSESSED | No execution has covered the scope since the fix. | Nothing is concluded until an execution covers the scope. |
| 8 | VERIFIED_FIXED | None of the above: an execution with equivalent coverage no longer observes the finding. | The finding becomes VERIFIED_FIXED; observing it again later reopens it (REOPENED). |

### State precedence

A finding has a **workflow status** (the states above), at most one **active decision** (an unexpired risk acceptance or false-positive decision) and its **latest verification result**; a remediation has its own status. Only the finding state machine writes the workflow status, applying these rules in order:
1. An active false-positive decision that covers the fingerprint keeps FALSE_POSITIVE; a new observation is recorded but reopens only if the evidence condition of the decision changed.
2. An active risk acceptance keeps ACCEPTED_RISK until it expires or is revoked; then the finding returns to CONFIRMED and is reassessed — unless a verification after the acceptance proved the fix, in which case it becomes VERIFIED_FIXED: the most recent proven fix holds until later evidence.
3. A new observation after VERIFIED_FIXED reopens the finding (REOPENED) — a regression.
4. VERIFIED_FIXED only comes from a verification result, never from a remediation status alone.
5. FIXED_PENDING_VERIFICATION when the linked open remediations reached MITIGATION_APPLIED or PENDING_VERIFICATION; when two remediations cover the same finding and only one finishes, the finding follows the least advanced open one.
6. Disappearing from a partial or failed execution never changes the status (`RF-VM-04`).

### Events out of order

Events apply in the order of their **observed time**; a late event never overrides a newer decision and is kept in the history. Two decisions with the same instant apply in the order they were recorded (database sequence). A decision that expires while an execution is being processed is evaluated at the observed time of each observation.

### Networks and trust

- `edge`: `web`. `backend`: `web` (proxy only), api, worker, cron, postgres, redis. `sandbox`: runner and redis. Scanner containers: `--network none`. DAST: an internal `dast-lab` network with ZAP and the lab web app, without a route outside.
- Scanner vulnerability databases (OSV offline, Trivy DB) are downloaded by a dedicated networked job and mounted read-only into the scanners.
- Server egress goes only through the shared egress guard: allowlist, DNS resolved once and validated, private and metadata ranges blocked, redirects kept in scope. Allowed destinations: the intelligence sources (KEV, EPSS, NVD, CVE Program, OSV, CWE), GitHub, registered webhooks, the configured SMTP server, the configured Greenbone GMP host, scanner database downloads (`scanner-db-sync` jobs), the optional Semgrep Registry sync and the container registry for pinned scanner images. Nothing else, and never from inside a scanner container.

### Observability

JSON logs (structlog) with `request_id`, `job_id`, `scan_id`; Prometheus metrics at `/metrics` (queues, latency, enrichment failures, last synchronizations); `/health/live` and `/health/ready`; a health page on the web and `argus status` in the CLI. Prometheus and Grafana are optional. Readiness depends only on the **essential** components (api, PostgreSQL, Redis, worker heartbeat); **optional** components (runner and scanners, DAST lab, SMTP, Greenbone, each intelligence source) report `ok`, `degraded`, `disabled` or `unavailable` without failing readiness, so turning an optional profile off never marks the product as down.

## Data model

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
| Automation | `Schedule`, `AutomationRun`, `OutboxEvent` |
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
- **Minimization comes first:** secret values are replaced by an HMAC (computed on the server with the instance pepper) and a masked preview before anything is stored — raw artifacts, logs, CLI bundles and imported reports included. A secret that arrives already masked in a CLI bundle has no instance HMAC; its identity is limited and a match with a server-scanned secret is only proposed for review (ADR-019). For every other class the retention policy defines what is kept, for how long and what remains:

| Class | Kept while retained | Kept after expiry |
|---|---|---|
| Raw artifact (scanner output, uploaded report) | the minimized file, hash, size, format version | hash, size, format version, source and the normalized fields extracted |
| Observation original (`raw` JSONB) | size-limited original | normalized fields, fingerprint, source and execution reference |
| Code snippet evidence | numbered snippet without secrets | file, line range and hash |
| Logs | full | a summary on the execution |
| Findings, decisions, assessments, verification results, history, audit | permanent | permanent |

After expiry a finding, comparison or decision still explains itself: the permanent record names the evidence that existed, its hash and the expiry date. The same policy applies to the CLI, imports, reports and the demo.

## Risk prioritization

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

## Security model

**Assets to protect:** credentials and sessions · the organization's map of weaknesses (findings, assets, exposure) · snapshots of analyzed code · integration tokens · the audit trail · the integrity of priorities and exceptions.

**Trust boundaries:** 1. browser ↔ `web`/`api` · 2. CLI/CI ↔ `api` · 3. `api`/`worker` ↔ PostgreSQL/Redis · 4. `worker` ↔ `runner` · 5. `runner` ↔ scanner container · 6. scanner ↔ **analyzed code (assumed malicious)** · 7. server ↔ external intelligence sources and GitHub · 8. report uploads (untrusted) · 9. ZAP ↔ lab target · 10. webhook/SMTP egress.

| Threat | Example in ARGUS | Controls |
|---|---|---|
| **S**poofing | Session theft; leaked CI token | HttpOnly/SameSite cookie, rotation, CSRF; hashed, scoped, expiring tokens; MFA |
| **T**ampering | Silent priority change; repository with hooks/symlinks; forged report | Justified, audited overrides; `git archive` snapshot without hooks; hash and origin of every import; the server renormalizes CLI bundles |
| **R**epudiation | “I never approved that risk” | Insert-only audit with actor, origin and diff |
| **I**nformation disclosure | Detected secret displayed; IDOR on findings; report with source code | HMAC + mask; scope-based authorization; reports without secrets or code; redacted logs |
| **D**enial of service | Zip bomb; huge scanner output; repository with millions of files | Upload, decompression, output, CPU, memory and time limits; bounded queue concurrency |
| **E**levation of privilege | Scanner container escape; self-promotion; Semgrep rule with code | Container without network, read-only, non-root, cap-drop, runner without database; tested RBAC matrix; rule packs are validated YAML only |

Abuse cases that become tests: repositories with a symlink to `/etc/passwd`, `.git/hooks/post-checkout`, a submodule pointing to the network, a `.gitattributes` filter, a 5 GB file or a `../` file name · a scanner that prints 2 GB, loops or tries to reach the network · Greenbone XML with an external entity or exponential expansion; CSV with `=HYPERLINK(...)` · webhooks or DAST targets pointing to `169.254.169.254`, `localhost`, internal networks, DNS rebinding or out-of-scope redirects · `<script>`/Markdown in finding messages · an Owner reading another owner's finding; a Viewer calling a write endpoint · tokens in GitHub clone logs; detected secrets in notifications · a tampered scanner image (digest and signature verified before use).

**Accepted residual risks:** the `runner` controls the container engine, so a compromised runner compromises the host — mitigated by a rootless engine, a runner without ports or secrets, and explicit documentation. Lookups to NVD/EPSS/OSV reveal which public CVEs/packages interest the instance; offline operation with a snapshot is supported. Each residual risk is accepted by an ADR: the runner and container engine by ADR-008, the lookups by ADR-015. In `docs/`, each security commitment also appears next to the domain it affects and points back to the threat model.

## Architecture decisions

See the [architecture decision index](docs/architecture/decisions/README.md) for record paths and statuses.

| ADR | Decision |
|---|---|
| [ADR-001](docs/architecture/decisions/README.md#adr-001) | One ARGUS product joining the unified scanner and risk management, with web and CLI |
| [ADR-002](docs/architecture/decisions/README.md#adr-002) | Modular monolith with RQ workers from the same codebase |
| [ADR-003](docs/architecture/decisions/README.md#adr-003) | Monorepo with uv workspace and pnpm |
| [ADR-004](docs/architecture/decisions/README.md#adr-004) | Web and CLI share one OpenAPI; the local CLI uploads raw outputs and the server renormalizes |
| [ADR-005](docs/architecture/decisions/README.md#adr-005) | Domain model separating catalog, observation, finding, risk, remediation and exception |
| [ADR-006](docs/architecture/decisions/README.md#adr-006) | PostgreSQL 18, SQLAlchemy 2.1 and Alembic with UUIDv7, UTC and JSONB for originals |
| [ADR-007](docs/architecture/decisions/README.md#adr-007) | Redis 8 and RQ 3 with separate queues and rq cron |
| [ADR-008](docs/architecture/decisions/README.md#adr-008) | Scanners in ephemeral containers through an isolated runner |
| [ADR-009](docs/architecture/decisions/README.md#adr-009) | The analyzed repository is untrusted |
| [ADR-010](docs/architecture/decisions/README.md#adr-010) | Scanner vulnerability databases downloaded by a dedicated job and mounted read-only |
| [ADR-011](docs/architecture/decisions/README.md#adr-011) | Semgrep CE as the SAST engine with own rules; the Registry is never redistributed; Opengrep as an alternative |
| [ADR-012](docs/architecture/decisions/README.md#adr-012) | Deterministic fingerprints per type and conservative correlation |
| [ADR-013](docs/architecture/decisions/README.md#adr-013) | Normalized severity scale preserving the original, with no fictitious CVSS |
| [ADR-014](docs/architecture/decisions/README.md#adr-014) | Deterministic, rule- and factor-based risk engine with a versioned policy and mandatory explanation |
| [ADR-015](docs/architecture/decisions/README.md#adr-015) | Intelligence sources with local cache, per-value provenance and offline operation |
| [ADR-016](docs/architecture/decisions/README.md#adr-016) | Linked finding and remediation states, and verification by equivalent coverage |
| [ADR-017](docs/architecture/decisions/README.md#adr-017) | Server-side web sessions and scoped opaque tokens for CLI/CI, with Argon2id |
| [ADR-018](docs/architecture/decisions/README.md#adr-018) | RBAC with four roles, fine-grained permissions and ownership scope |
| [ADR-019](docs/architecture/decisions/README.md#adr-019) | Detected secrets are never persisted; integration credentials are encrypted |
| [ADR-020](docs/architecture/decisions/README.md#adr-020) | Frontend with React 19, Vite, strict TypeScript, Tailwind 4, shadcn/ui and TanStack |
| [ADR-021](docs/architecture/decisions/README.md#adr-021) | CLI with Typer, Rich and Textual; token in the keyring; stable outputs and exit codes |
| [ADR-022](docs/architecture/decisions/README.md#adr-022) | Reports with autoescaped Jinja2, PDF with WeasyPrint and protected CSV |
| [ADR-023](docs/architecture/decisions/README.md#adr-023) | DAST only as baseline/passive on authorized lab targets in an isolated network |
| [ADR-024](docs/architecture/decisions/README.md#adr-024) | Demo mode through the same services, marked data and an intelligence snapshot with provenance |
| [ADR-025](docs/architecture/decisions/README.md#adr-025) | Git flow on main only for now, one branch and pull request per issue, economical CI and the existing public repository |
| [ADR-026](docs/architecture/decisions/README.md#adr-026) | Supply chain of ARGUS itself: locked versions, digests, signatures and dogfooding |
| [ADR-027](docs/architecture/decisions/README.md#adr-027) | GitHub through a read-only fine-grained token; GitHub App as an evolution |
| [ADR-028](docs/architecture/decisions/README.md#adr-028) | Observability with JSON logs, Prometheus metrics and health checks, without a mandatory external stack |
| [ADR-029](docs/architecture/decisions/README.md#adr-029) | Notifications through a transactional outbox with in-app, signed webhook and optional SMTP |
| [ADR-030](docs/architecture/decisions/README.md#adr-030) | Greenbone: import exported XML first and read over GMP, never starting scans |

## Technology stack

Everything is free and compatible with AGPL-3.0. The **Version** column is the **planned** version, not a tested one — nothing has been installed or tested yet:

- an exact number (`70.0`) or a series (`2.1.x`, `3.x`) was checked on the official release pages on 16 Dec 2026; a series means the latest patch of that line when the dependency is added;
- `current` was not pinned during planning and means the latest stable release when the dependency is added.

When a dependency is added, its exact version is **verified** (version, date and source) and pinned in a lockfile or by digest; from then on each version is tracked in four stages: planned, verified, **tested** (the version the test suites ran against) and **distributed** (the version shipped in the released artifact).

**Backend and workers**

| Technology | Version | License | Why |
|---|---|---|---|
| Python | 3.14 (3.15 runs in a scheduled job) | PSF | Mature ecosystem on 3.14 |
| FastAPI | 0.168.x | MIT | Native OpenAPI, Pydantic, async |
| Pydantic / pydantic-settings | 2.14.x | MIT | Strict validation and environment settings |
| SQLAlchemy | 2.1.x | MIT | Typed ORM, parameterized queries |
| Alembic | 1.20.x | MIT | Versioned migrations |
| psycopg | 3.x | LGPL-3.0 | Modern PostgreSQL driver |
| PostgreSQL | 18.x (re-evaluate 19 before v1.0) | PostgreSQL | JSONB, partial indexes, maturity |
| Redis | 8.12.x (Valkey 9.2 compatible) | AGPLv3/RSAL/SSPL (Valkey: BSD-3) | Queues, sessions, cache |
| RQ | 3.1 (native `rq cron`, concurrency `RateLimit`) | BSD-2 | Simple queues, timeouts, retries, scheduling |
| structlog / prometheus-client | current | MIT / Apache-2.0 | JSON logs and metrics |
| argon2-cffi / cryptography | current | MIT / Apache-2.0 | Argon2id and AES-GCM |
| defusedxml | current | PSF | Safe XML (Greenbone) |
| httpx | current | BSD-3 | HTTP with timeouts |
| Jinja2 + WeasyPrint | WeasyPrint 70.0 | BSD-3 | HTML and PDF reports |
| python-gvm | 27.11.x | GPL-3.0 (AGPL compatible) | Greenbone GMP read access |
| uv / ruff / mypy | uv 0.13 · ruff 0.17 · mypy 2.4 | MIT / Apache-2.0 | Workspace, lint/format, types |
| pytest / hypothesis / respx | current | MIT / MPL-2.0 / BSD | Tests, property-based tests, HTTP mocking |

**CLI**

| Technology | Version | License | Why |
|---|---|---|---|
| Typer | 0.29.x | MIT | Typed commands, completions |
| Rich | 15.x | MIT | Tables and progress |
| Textual | 8.2.x | MIT | Terminal dashboard (`argus tui`) |
| keyring | current | MIT | Token in the system keyring |
| datamodel-code-generator | current | MIT | Client models from the OpenAPI |

**Frontend**

| Technology | Version | License | Why |
|---|---|---|---|
| Node.js | 26 LTS | MIT | Build |
| pnpm | 12.x | MIT | JS workspace |
| TypeScript | 7.0 (strict) | Apache-2.0 | Types |
| React | 19.3 | MIT | UI |
| Vite | 8.4 | MIT | Build and dev server |
| Tailwind CSS | 4.3 | MIT | Styling with design tokens |
| shadcn/ui (Radix) | CLI 4.x | MIT | Accessible components, own code |
| TanStack Query / Router / Table | v5 / current / v8 | MIT | Data, typed routes with search params, tables |
| Recharts | 3.11 | MIT | Charts |
| react-hook-form + zod | current | MIT | Forms |
| react-i18next | current | MIT | Brazilian Portuguese + English |
| openapi-typescript | current | MIT | Typed client |
| Vitest / Testing Library / MSW / Playwright | 5.1 / current / current / 1.66 | MIT / Apache-2.0 | Unit, component and e2e tests |
| ESLint + Prettier | current | MIT | Quality |

**Infrastructure**

| Technology | Version | License | Why |
|---|---|---|---|
| Docker Engine + Compose v2 | current (rootless Podman best effort) | Apache-2.0 | Local environment and sandbox |
| Caddy | 2.11 | Apache-2.0 | Static SPA, proxy, headers, local TLS |
| GitHub Actions | actions pinned by SHA | — | Economical CI |
| cosign | 3.1 | Apache-2.0 | Verify signed images and binaries |

**Scanners**

| Tool | Version | License | Notes |
|---|---|---|---|
| Semgrep CE | 1.189.0 | Engine LGPL-2.1 | Registry rules are under the *Semgrep Rules License v1.0*: internal use only, **never redistributed** |
| Opengrep (alternative) | 2.2.0 | LGPL-2.1 | Compatible fork; same adapter |
| OSV-Scanner | 2.7.1 | Apache-2.0 | `scan source`, `--format json`, offline database |
| Gitleaks | 8.30.1 | MIT | `dir`, `git`, `--redact`, `--report-format json/sarif` |
| Trivy | 0.77.0 | Apache-2.0 | **Supply-chain incident in March 2026**: v0.69.4–0.69.6 and `trivy-action` tags were compromised (CVE-2026-33634). Only verified versions, by digest, never `trivy-action` by tag |
| Syft | 1.57.2 | Apache-2.0 | Emits CycloneDX up to 1.7; ARGUS generates **1.6** for interoperability and imports 1.4–1.7 |
| OWASP ZAP | 2.17.1, `ghcr.io/zaproxy/zaproxy:stable` by digest | Apache-2.0 | Baseline through the Automation Framework |
| Greenbone Community | optional lab only | AGPL/GPL | Never a requirement of ARGUS |

**Intelligence sources**

| Source | Access | Notes |
|---|---|---|
| CISA KEV | `https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json` + schema in `cisagov/kev-data` | Daily; `dueDate` is a reference for US federal agencies, not an obligation |
| FIRST EPSS | daily CSV `epss_scores-current.csv.gz` + API `https://api.first.org/data/v1/epss` | Model v4; the API only for point lookups |
| NVD | API 2.0 `services.nvd.nist.gov/rest/json/cves/2.0` | 5 requests per 30 s without a key, 50 with a key in the `apiKey` header; `lastMod*` windows |
| CVE Program | CVE Services / `CVEProject/cvelistV5` (includes CISA ADP Vulnrichment) | Fallback when NVD has not analyzed a CVE |
| OSV | `https://api.osv.dev/v1/` (`query`, `querybatch`, `vulns/{id}`) + per-ecosystem dumps | Packages and aliases |
| CWE | Official MITRE XML | Names and categories |

**Standards:** SARIF 2.1.0 · CycloneDX 1.4–1.7 · CVSS 3.1 and 4.0 · PURL · CPE 2.3 · CWE · OWASP Top 10 (current edition) · OWASP ASVS 5.0 (hardening checklist before v1.0).

## REST API

- Prefix `/api/v1`; JSON; the OpenAPI generated by FastAPI is **the contract** of both clients.
- Errors as **RFC 9457 Problem Details** (`application/problem+json`) with `type`, `title`, `status`, `detail`, `instance`, validation `errors[]` and `request_id`.
- Cursor pagination (`?limit=&cursor=`, max 200), sorting `?sort=-priority,first_seen`, documented query filters per resource. Every sort ends with `id` as a tie-breaker; the cursor carries the last sort key and id, and every page carries `as_of`. An item whose sort key changes between pages can move, so exports and bulk actions select by filter on the server instead of walking pages.
- `Idempotency-Key` on expensive creations (scans, imports, reports), kept 24 h and recorded with the created resource: the same key with a different body returns `422`, a concurrent repeat waits for the first result, and after expiry or a Redis restart a repeated key is checked against the stored resource before anything is created. `ETag` + `If-Match` on triage and remediation edits.
- Long operations (scans, imports, reports, recalculation, gate evaluation) answer `202 Accepted` with a status resource; while a risk evaluation is pending, reads say so (`assessment.status = pending`) instead of showing an older priority as current. HTTP statuses describe the request; CLI exit codes are mapped by the CLI (a gate still pending after the wait time is exit code 7).
- `GET /api/v1/meta` returns the API version, the server version and the supported results-bundle formats; the CLI reads it before uploading.
- Authentication: session cookie + CSRF (web) or `Authorization: Bearer <token>` (CLI/CI); authorization on every route.
- ISO 8601 dates in UTC; missing data comes with an explicit state (`unknown`, `unavailable`, `not_applicable`), never zero.

| Resource | Main operations |
|---|---|
| `/auth` | login, logout, me, CSRF, MFA |
| `/users`, `/tokens` | users, roles, sessions; personal and service tokens |
| `/meta` | API and server versions, supported bundle formats |
| `/organization`, `/business-units` | configuration, units and scales (administration is web-only in v1.0) |
| `/assets` | CRUD, identifiers, relations, observations, identity review, aggregated risk |
| `/projects`, `/repositories` | CRUD, revisions, analysis configuration, rule packs |
| `/scans`, `/scanners` | create, list, detail, streamed logs, cancel; scanner status |
| `/executions` | compare two executions, scan or import; gate evaluation of an execution |
| `/bundles` | results bundle upload from the CLI |
| `/imports` | upload, format choice, preview, mapping templates, list, detail, per-record errors |
| `/findings` | list, detail, transitions, assignment, comments, bulk, history, correlations |
| `/dependencies`, `/secrets` | specialized SCA and secret views |
| `/vulnerabilities`, `/intelligence` | catalog and CVE detail; KEV, EPSS, source status, manual sync, offline snapshot for the CLI |
| `/risk` | policies (versions, validation, simulation, activation), assessments, overrides, CVSS × contextual comparison |
| `/remediations`, `/verifications` | lifecycle, evidence, manual verification |
| `/sla` | policies, calendar, clocks, overdue |
| `/risk-acceptances`, `/false-positives` | requests, decisions, revocation, expiry; scoped false-positive decisions |
| `/sboms` | generate, import, components, diff, export |
| `/dast` | authorized targets, runs |
| `/automations` | schedules (edit on the web), runs, run now |
| `/notifications` | inbox, preferences, rules, webhooks |
| `/reports`, `/analytics` | generate, history, download; indicators and series |
| `/integrations` | GitHub, GMP, SMTP, webhooks, connection test |
| `/audit` | query and export |
| `/health/*`, `/metrics` | health and metrics (outside `/api/v1`) |

### Web and CLI parity

| Capability | Web | CLI |
|---|---|---|
| Login, profile, tokens | ✔ | `argus login/logout/whoami`, `argus admin tokens` |
| Users and audit | ✔ | `argus admin users`, `argus admin audit` |
| Organization, units and scales | ✔ | not in v1.0: administration is web-only; `argus assets show` displays the scales |
| Assets and reconciliation | ✔ | `argus assets ...` |
| Projects, repositories and analysis configuration | ✔ | `argus projects ...` |
| Server scans, logs, cancel | ✔ | `argus scans run/list/show/logs --follow/cancel` |
| Compare executions and commits | ✔ | `argus scans compare A B [--fail-on-new N]` |
| Local scan without a server + severity/KEV gate | — | `argus scan` |
| CI gate with the server policy | results on the web | `argus ci` |
| Import | ✔ (mapping wizard) | `argus imports upload --map file.yml` |
| Findings, triage, bulk, correlations | ✔ | `argus findings list/show/triage/assign/comment/history/correlations` |
| Dependencies and secrets | ✔ | `argus findings list --type sca/secret` |
| Risk: explain, policies, override | ✔ (editor + simulator) | `argus risk explain/policy/override` |
| Remediation, evidence, verification | ✔ | `argus remediations ...` |
| SLA and exceptions | ✔ | `argus sla ...`, `argus exceptions ...` |
| Intelligence | ✔ | `argus intel status/sync/cve show/cache pull` |
| SBOM | ✔ | `argus sbom generate/import/diff/export` |
| DAST | ✔ | `argus dast targets/run` |
| Reports | ✔ (including schedule editing) | `argus reports generate/list/download`, `argus reports schedule create/list/disable` |
| Dashboards and analytics | ✔ (charts) | `argus analytics summary/series` and the overview of `argus tui` |
| Automations | ✔ (schedule editing) | `argus automations list/show/run` (read and run now) |
| Integrations, notifications | ✔ | not in v1.0: configuration is web-only; `argus status` shows their health |

## CLI

**Installation and configuration (target):** from local wheels (`make cli-wheels`, then `uv tool install dist/argus_cli-*.whl --find-links dist/`) until the package is published; command `argus`; container images for CI. Profiles live in `~/.config/argus/config.toml` (`[profiles.default] server = "https://argus.local"`), selected with `--profile` or `ARGUS_PROFILE`. The token is stored in the system keyring, with a `0600` file fallback and a warning; `ARGUS_TOKEN` is used in CI and is never printed.

```text
argus
├── login | logout | whoami | status | version | completion
├── scan [PATH] [--scanners semgrep,osv,gitleaks,trivy-fs,syft] [--engine container|native]
│       [--output table|json] [--format sarif|cyclonedx --out FILE] [--fail-on critical|high|medium|low|kev]
│       [--baseline FILE] [--upload --project NAME] [--enrich]
├── ci  [PATH] --project NAME [--fail-on P0..P4] [--baseline REF] [--wait SECONDS]
│       [--format sarif --out FILE]  (server policy; always uploads; needs a server)
├── assets       list | show [--owners|--history] | create | update | identifiers | relations | review
├── projects     list | show | create | update | repos add|list
│                config show|set | rules upload
├── scans        run | list | show | logs [--follow] | cancel
│                compare A B [--fail-on-new N]
├── imports      upload FILE [--input-format auto|trivy|openvas|sarif|cyclonedx|csv|json] [--map map.yml]
│                list | show | errors | continue ID --input-format FORMAT
├── findings     list | show
│                triage | assign | comment | history
│                correlations
├── risk         explain FINDING | policy show|validate|simulate|activate | override
├── remediations list | show | create | assign | status | evidence add
│                verify
├── sla          status | overdue
├── exceptions   request | approve | reject | revoke | list | history
│                false-positive
├── intel        status | sync kev|epss|nvd|osv | cve show CVE-ID | cache pull
├── sbom         generate PATH|IMAGE | import FILE | diff A B | export [--format cyclonedx]
├── dast         targets list|create | run TARGET
├── reports      generate --type technical|executive --format html|json|csv|pdf
│                list | download | schedule create|list|disable
├── analytics    summary | series
├── automations  list | show | run
├── admin        users | tokens | audit
└── tui
```

`--fail-on kev` and `--enrich` read a local KEV/EPSS cache filled by `argus intel cache pull`; `--format cyclonedx` arrives with Syft.

**Outputs:** the global `--output table|json|csv` chooses how a command renders its result: Rich tables on a TTY; outside a TTY or with `--output json`, stable versioned JSON (`"schema": "argus.cli/v1"`) whose `data` field carries the same content as the API response, while the envelope (schema, pagination, warnings) belongs to the CLI; `--output csv` with CSV-injection protection; `--quiet`; `--no-color`/`NO_COLOR`; API errors rendered from Problem Details. Three options, three meanings: `--output` is the **presentation** of the command's result; `--format` exists only on commands that write a **document** (`scan`, `ci`, `reports generate`, `sbom export`) and selects the document written to stdout or to `--out FILE`; `--input-format` names the format of an **input** file (`imports upload`). `--output` and `--format` together are allowed only with `--out FILE` (the document goes to the file, the result summary to stdout); otherwise it is a usage error (exit code 2). Within `argus.cli/v1`, exit codes and table columns only change with a deprecation note in the CHANGELOG (ADR-021).

| Exit code | Meaning |
|---|---|
| 0 | Success; gate passed |
| 1 | Gate failed (findings above the threshold) |
| 2 | Invalid usage or arguments |
| 3 | Scanner failure or partial scan with `--strict` |
| 4 | Authentication or authorization |
| 5 | Server unavailable or network error (`argus ci` never passes without its server) |
| 6 | Invalid input (file, format) |
| 7 | Pending: the server did not finish the evaluation within the wait time (`argus ci`); never a pass |
| 8 | Partial: a bulk operation applied some items and refused others; per-item results are printed |

**Local mode:** `argus scan` analyzes the working tree as it is, uncommitted changes included; the result records the commit, `dirty: true` and the number of modified paths, and the server stores that coverage as *working tree*, never as the commit snapshot. `ContainerExecutor` is the default; `NativeExecutor` (tools installed on the machine) is best effort and declared in the coverage.

**Results bundle (local mode → server):** `argus scan --upload` sends a `manifest.json` (bundle format version, CLI version, commit, dirty flag, tools, versions, configuration, hashes) plus the raw output of each scanner **without secret values**: Gitleaks runs with `--redact` and the bundle builder replaces any remaining secret by its mask before writing; the value never leaves the machine, so the server cannot compute the instance HMAC for it (see minimization in [Data model](#data-model)). The server checks integrity (hashes), records the declared provenance as *client-reported*, revalidates and **renormalizes** with its own parsers; CLI normalization is only for local display. The server accepts the current bundle format and the previous one and rejects anything else with a Problem Details error naming the supported versions.

CI example (target):

```yaml
- run: argus ci . --project shop-web --fail-on P1 --baseline branch:main --format sarif --out argus.sarif
  env:
    ARGUS_SERVER: ${{ vars.ARGUS_SERVER }}
    ARGUS_TOKEN: ${{ secrets.ARGUS_TOKEN }}
```

## Web application

| Group | Pages |
|---|---|
| Overview | Overview |
| Inventory | Assets · Projects |
| Analysis | Scans · Imports · DAST Lab |
| Findings | Findings · Dependencies · Secrets · SBOM |
| Risk | Prioritization · Intelligence (CVE, KEV, EPSS, sources) |
| Management | Remediation · SLA · Exceptions |
| Reports | Reports · Analytics |
| Administration | Integrations · Automations · Notifications · Settings (users, roles, tokens, organization, policies, retention, audit) |

**Interaction patterns**
- TanStack tables with cursor pagination, configurable columns, filters and sorting reflected in the URL (shareable links).
- Empty, loading and error states on every screen; no made-up numbers; a permanent **DEMO** banner when data is demonstration data.
- Missing data shown as “unknown”, “unavailable” or “not applicable” (the three states of `RF-RSK-03`) with a tooltip that explains which, never as zero.
- Destructive or sensitive actions require confirmation and a justification; no decorative button without a function.
- Code snippets with line numbers, line highlighting and masked secrets; scanner text always rendered as plain text.
- A “Why this priority?” panel on every finding.

**Language:** Brazilian Portuguese by default, English completed before v1.0 (react-i18next).

**Visual identity:** dark mode by default (light optional), Inter / IBM Plex Sans and JetBrains Mono, subtle motion, no “hacker” aesthetic. Contrast follows WCAG 2.2 AA (success criteria 1.4.3 and 1.4.11): normal text needs 4.5:1, large text and indicators 3:1. Each color therefore has a **fill** value (badges, buttons, charts) and a **text** value (links and colored text on `bg` or `surface`). Ratios were computed with the WCAG relative-luminance formula; the light theme follows the same rule.

| Token | Fill | Text on `bg` / `surface` | Use | Contrast |
|---|---|---|---|---|
| `bg` | `#0B0F14` | — | background | — |
| `surface` | `#121821` | — | cards, tables | — |
| `text` | — | `#E5E7EB` | body text | 15.5 / 14.4 |
| `primary` | `#1E3A8A`, white label | — | navigation, primary actions | white on fill 10.4 |
| `accent` | `#0F766E`, white label | `#2DD4BF` | highlights, links, success | white on fill 5.5 · text 10.3 / 9.6 |
| `muted-accent` | `#6D5BD0`, white label | `#A78BFA` | intelligence, secondary charts | white on fill 5.2 · text 7.1 / 6.5 |
| `critical` | `#DC2626`, white label | `#F87171` | critical severity/priority only | white on fill 4.8 · text 6.9 / 6.4 |
| `high` | `#EA580C`, `#0B0F14` label | `#EA580C` | severity | dark on fill 5.4 · text 5.4 / 5.0 |
| `medium` | `#CA8A04`, `#0B0F14` label | `#CA8A04` | severity | dark on fill 6.5 · text 6.5 / 6.1 |
| `low` | `#2563EB`, white label | `#60A5FA` | severity | white on fill 5.2 · text 7.6 / 7.0 |
| `info` | `#64748B`, white label | `#94A3B8` | severity | white on fill 4.8 · text 7.5 / 7.0 |

Severity is never conveyed by color alone: a label or icon is always present.

## Planned quick start

> **Not runnable yet.** This is the target experience; it becomes the real quick start when the first version runs.

**Requirements**

| Need | For |
|---|---|
| Docker Engine with Compose v2 (rootless recommended) | Running the stack and the scanner sandbox |
| 16 GB RAM | Full stack with scanners; the light demo runs without heavy scanners |
| Python 3.14 and `uv` | Server and CLI development, building the CLI |
| Node.js 26 LTS and `pnpm` 12 | Web development |
| `git` and `make` | Repository and task runner |

**1 · Local stack from the repository (operational mode)** — the compose file lives in `infra/`; `make` wraps it.

```bash
git clone https://github.com/Buraddomoon/ARGUS.git
cd ARGUS
cp .env.example .env               # fill local values; never commit .env
make up                             # docker compose -f infra/compose.yml --profile core up -d
make bootstrap-admin                # first admin; the temporary password is shown once
```

Open the web application at the address printed by `make up`.

**2 · CLI from local artifacts** — no package index publication is assumed before v1.0.

```bash
make cli-wheels                     # builds argus-cli, argus-core and argus-scanners into dist/
uv tool install dist/argus_cli-*.whl --find-links dist/
argus login --server https://argus.local
argus status
argus scan . --fail-on high         # local mode, no server needed; P0–P4 gates use the server: argus ci
```

**3 · Demo on its own disposable instance**

```bash
make demo                           # separate compose project, database and volumes; fictitious data through the real services
make demo-reset                     # drops and recreates only the demo instance
```

**Developer commands (target):** `make check` (ruff, mypy, ESLint, tsc, fast tests), `make test`, `make fmt`, `make up`, `make down`.

## Quality and testing

| Layer | Tools | Content |
|---|---|---|
| Unit (`packages/core`) | pytest, hypothesis | normalization, fingerprints, correlation, risk engine (scenario table + properties), SLA, verification |
| Parser contract | pytest + `fixtures/` | **real** outputs of each scanner/report with the tool version recorded; malformed and huge files |
| Server integration | pytest + compose Postgres/Redis | API, RBAC matrix (role × route), migrations, jobs, outbox |
| Sandbox | pytest marked `slow` | real scanners on the lab projects; escape and limit cases |
| Web | Vitest, Testing Library, MSW | components, forms, tables, filters, empty/error states |
| CLI | Typer CliRunner + integration | outputs, exit codes, profiles, upload |
| E2E | Playwright | complete demonstration flow on the web |
| Security | dedicated tests | abusive uploads, SSRF, path traversal, stored XSS, IDOR, CSV injection, absent secrets |

Suites that share Postgres/Redis run sequentially, never in parallel.

**Performance protocol** (`RNF-PERF-01`..`03`): every measurement records the machine (CPU, RAM, disk), the versions of ARGUS and its dependencies, the dataset, its distribution and how it was generated, the concurrency and whether caches were cold or warm. A latency measurement is five rounds after one warm-up, each with at least 200 requests; the p95 is computed per round by the nearest-rank method over all its requests, and the median and spread of the five round values are reported. Asynchronous work is measured to completion (from the `202` to the final state, queue time included), never by the `202` alone. Required rates follow from the targets and are not measurements: about 167 risk reassessments per second, from the recalculation target (100k findings reassessed within 10 minutes on the reference machine while the finding list stays within `RNF-PERF-01`), and about 417 imported records per second, from `RNF-PERF-02` (50k records in under 2 minutes). Capacity is measured per data class (rows and bytes per day, index sizes, queue lag during an import, restore time for a stated volume). A target is met when all five round values are within it, and only by a recorded measurement; none was measured during planning. The first functional release records the three targets, cold and warm scans included, and v1.0 repeats them on the release candidate.

**First functional release — criteria:** starts locally · authentication, RBAC and the audit trail · economical CI · assets, projects and local repositories · authorized local analysis with Semgrep, OSV-Scanner and Gitleaks · report import (Trivy, Greenbone, SARIF, CycloneDX, CSV/JSON, CLI bundle) · normalized findings persisted and linked to assets, with cross-source correlation · KEV, EPSS and CVSS integrated · priorities computed and explained, policies edited and overridden with comparison, aggregated risk per asset and project · triage, remediation with owners and states, SLA, exceptions, false positives, history · fix verification and scan comparison · automation and notifications · dashboards with real data · basic reports · connected and local CLI and the TUI · green automated tests · documentation indexed · both [end-to-end flows](#end-to-end-flows) validated on web and CLI.

**v1.0 — criteria:** everything above + Trivy and Syft run by ARGUS · SBOM with diff · GitHub and CI gate · GMP read access proven against a real Greenbone lab instance · ZAP baseline in the lab · PDF · MFA · ASVS review · AA accessibility · English translation · tested backup/restore · README with real screenshots · license and secret verification on the distributed artifacts · reproducible demonstration. A release candidate is approved first, on one frozen commit of `main`; the tag and the release are then published from that same commit, with the artifacts verified on it.

No integration is declared complete without a real test; anything missing is listed as pending.

## Documentation

This README is the complete reference while the project is being built. As implementation starts, each part moves into its own file under `docs/` — scope and requirements, architecture and data model, risk engine, API, CLI, web, security and testing — listed in the [documentation index](docs/README.md), and this page keeps a summary with links to them.

Nobody needs to read everything before starting. Follow the path for your profile:

| Profile | Reading path |
|---|---|
| New contributor | [Getting started](#getting-started-with-the-project) → [Scope](#scope) → [Core concepts](#core-concepts) → [CONTRIBUTING.md](CONTRIBUTING.md) |
| Backend | [Scope](#scope) → [Requirements](#requirements) → [Architecture](#architecture) → [Data model](#data-model) → [Risk prioritization](#risk-prioritization) → [REST API](#rest-api) → [Quality and testing](#quality-and-testing) |
| Frontend | [Scope](#scope) → [Roles](#roles) → [End-to-end flows](#end-to-end-flows) → [Web application](#web-application) → [REST API](#rest-api) → [Quality and testing](#quality-and-testing) |
| CLI | [Interfaces](#interfaces) → [End-to-end flows](#end-to-end-flows) → [CLI](#cli) → [REST API](#rest-api) → [Quality and testing](#quality-and-testing) |
| QA | [End-to-end flows](#end-to-end-flows) → [Requirements](#requirements) → [Quality and testing](#quality-and-testing) |
| Design | [Roles](#roles) → [End-to-end flows](#end-to-end-flows) → [Web application](#web-application) |
| Security | [Security model](#security-model) → [Networks and trust](#networks-and-trust) → [Non-functional requirements](#non-functional-requirements) |
| DevOps | [Architecture](#architecture) → [Technology stack](#technology-stack) → [Planned quick start](#planned-quick-start) → [Quality and testing](#quality-and-testing) |
| Maintainer | [CONTRIBUTING.md](CONTRIBUTING.md) → [Architecture decisions](#architecture-decisions) → [Quality and testing](#quality-and-testing) → [Scope](#scope) |

### Documentation link check

With [uv](https://docs.astral.sh/uv/getting-started/installation/) installed, run this command from the repository root.

```bash
uv run scripts/docs_check.py
```

The checker scans this README and Markdown files under `docs/` for relative links, images and Markdown anchors. It skips external URLs and reports missing targets listed as `Planned` in the indexes as pending. Links that start with `/`, missing targets outside the planned set, and missing Markdown anchors cause a nonzero exit.

## Contributing

An issue is available once everything that blocks it is closed. Each change gets one branch and one pull request, from and to `main`, with real evidence of the tests. The repository is public. Never commit a secret, real data or a corporate report.

See [CONTRIBUTING.md](CONTRIBUTING.md) for the contribution workflow, [AGENTS.md](AGENTS.md) for agent sessions and [CHANGELOG.md](CHANGELOG.md) for changes.

## License and responsible use

ARGUS is licensed under the [GNU Affero General Public License v3.0](LICENSE).

ARGUS is a defensive tool. Use it only on code, systems and applications you own or are explicitly authorized to analyze. It is designed never to scan networks, never to run active DAST and never to change the systems it analyzes. Follow [SECURITY.md](SECURITY.md) to report a vulnerability in ARGUS.
