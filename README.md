# ARGUS

**Automated Risk Grading and Unified Scanner — A.R.G.U.S.**

ARGUS is a self-hosted, open source (AGPL-3.0) platform for **Application Security** and **risk-based Vulnerability Management**. It runs real security scanners against authorized code, images and lab applications, imports results from other tools, normalizes and correlates everything into one finding model, enriches it with public threat intelligence (CISA KEV, FIRST EPSS, NVD/CVE, OSV, CWE), and prioritizes it with a deterministic, explainable risk engine. It then tracks remediation, SLAs, exceptions and fix verification. There is **one backend** and **two interfaces**: a **web application** and a **command-line interface** (`argus`), which also has a terminal dashboard.

## Status

- **What exists today:** the plan only — this README (the baseline specification), the issues grouped in nine milestones and the map, [issue #1](https://github.com/Buraddomoon/ARGUS/issues/1). **Nothing runs yet.**
- **Next demonstration:** the one-command local stack with visible component health (#49). Two internal demonstrations follow on the way: finding search (#128) and report import (#160). The first functional release is the gate #286; v1.0 is approved by #338 and published by #351 with the owner's authorization.
- **Where to start:** the map #1 — release gates, exceptions that need the owner, and the suggested order. The plan was revised on 16 Dec 2026 after two architecture and delivery audits; each decision is recorded in the section it affects.

## Contents

- [Why ARGUS](#why-argus)
- [Scope](#scope)
- [End-to-end flows](#end-to-end-flows)
- [Architecture at a glance](#architecture-at-a-glance)
- [Documentation map](#documentation-map)
- [Contributing](#contributing)
- [License and responsible use](#license-and-responsible-use)
- [Reference specification](#reference-specification): [Interfaces](#interfaces) · [Planned quick start](#planned-quick-start) · [Features](#features) · [Roles](#roles) · [Requirements](#requirements) · [Architecture](#architecture) · [Data model](#data-model) · [Risk prioritization](#risk-prioritization) · [Technology stack](#technology-stack) · [Security model](#security-model) · [REST API](#rest-api) · [CLI](#cli) · [Web application](#web-application) · [Quality and testing](#quality-and-testing) · [Architecture decisions](#architecture-decisions) · [Glossary](#glossary)

## Why ARGUS

ARGUS joins two product specifications into one system:

| Origin | Part of ARGUS | Responsibility |
|---|---|---|
| VulnGuard | **Unified Scanner** | Run real scanners (SAST with Semgrep CE, SCA with OSV-Scanner, secrets with Gitleaks, containers and configuration with Trivy, SBOM with Syft, baseline DAST with OWASP ZAP) over authorized code, images and applications, in isolation. |
| VulnPulse | **Automated Risk Grading** | Ingest its own and imported results (Greenbone/OpenVAS, Trivy, SARIF, CycloneDX, CSV/JSON), normalize, correlate, enrich (NVD/CVE, EPSS, CISA KEV, OSV), prioritize with an explainable deterministic engine and follow remediation, SLA, exceptions and fix verification. |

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

## Scope

**In scope up to v1.0:** identity, RBAC and audit · organization and units · asset inventory with identity reconciliation · projects and repositories (authorized local and GitHub) · scan engine with isolation · Semgrep CE, OSV-Scanner, Gitleaks, Trivy, Syft, ZAP baseline · Trivy/Greenbone/SARIF/CycloneDX/CSV/JSON import and GMP read access · normalization, fingerprints and correlation · KEV/EPSS/NVD/CVE/OSV/CWE intelligence · explainable versioned risk engine · triage, remediation, verification, comparison · SLA, risk acceptance, false positives · automation and notifications · dashboards, analytics and reports (HTML/JSON/CSV/PDF) · SBOM · CI/CD gate · complete CLI and TUI · demo mode and lab · documentation and tests.

**By version**

| Version | Gate | Contents |
|---|---|---|
| First functional release | #286 | Milestones 1–6: everything the two [end-to-end flows](#end-to-end-flows) need on web and CLI, plus the audit trail, economical CI, correlation, every report import format, policy editing, aggregated risk, notifications and the TUI. |
| v1.0 | #338 approves a release candidate; #351 publishes it with the owner's authorization | Milestones 7–9: Trivy and Syft run by ARGUS, SBOM, GitHub, CI gate, GMP read access, the ZAP baseline in the lab, PDF, MFA, hardening, accessibility, English and backup/restore. |

The DAST lab is part of v1.0 (owner's decision of 16 Dec 2026); each lab target still needs its own recorded authorization before any run. The checklists of both gates are in [Quality and testing](#quality-and-testing).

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

## End-to-end flows

These two flows define what the first functional release demonstrates (#286). Each step has a stable ID used by the test strategy (#13), the end-to-end suites (#287, #288) and the release checklist (#289). **Starts in** says from which interface the step is executed; **Visible in** says where its result must be checked. Parity in #286 means exactly this table — not that every step runs from both interfaces. Demo data is fictitious and marked; intelligence comes from a dated public snapshot.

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
| RM-14 | Apply the fix and move the remediation to pending verification. | web, CLI | web, CLI |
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
| AS-07 | Apply the lab fix script and commit. | outside the product (lab script, #285) | — |
| AS-08 | Scan the new commit: fix verification reports VERIFIED_FIXED for the fixed findings and keeps the others open. | web, CLI | web, CLI |
| AS-09 | Compare the two commits: new, resolved, persistent and inconclusive. | web, CLI | web, CLI |
| AS-10 | Run `argus scan` locally with a severity gate, upload the results bundle and see the server renormalize it into the same project. | CLI (local mode) | CLI, then web |

The web suite (#287) starts from a clean database and records a database dump and its time before its first action; the CLI suite (#288) restores that dump and compares business identifiers, states and totals with the web run.

## Architecture at a glance

- **One backend:** a FastAPI modular monolith with PostgreSQL, Redis/RQ workers and a scheduler, all from one Python package.
- **Isolated execution:** a runner without database access starts each scanner in an ephemeral container without network, over a read-only snapshot of an authorized commit.
- **Two clients, one contract:** the React web app and the `argus` CLI are generated from the same OpenAPI; the CLI can also scan locally without a server.
- **Explainable risk:** a pure, versioned engine computes P0–P4 with factors and data gaps; side effects leave through a transactional outbox.

Figures and details: [Architecture](#architecture), [Data model](#data-model) and [Risk prioritization](#risk-prioritization).

## Documentation map

**Shortcuts** — *users:* [Scope](#scope), [End-to-end flows](#end-to-end-flows), [Interfaces](#interfaces), [Roles](#roles) · *integrators:* [REST API](#rest-api), [Web and CLI parity](#web-and-cli-parity), [CLI](#cli) · *contributors:* the map [#1](https://github.com/Buraddomoon/ARGUS/issues/1), [Contributing](#contributing), [Architecture decisions](#architecture-decisions).

The plan lives in two places: this README (the baseline text) and the issues (the work). Each baseline section moves to its own file through the issue below. #343 creates the indexes first, in reading order (terms and roles → journeys and acceptance examples → requirements → architecture with boundaries and data ownership → identity, data, risk and states → contracts and parity → interface guides → integrations → tests, operations and recovery). Each documentation issue edits only its own README sections and keeps their anchors; #2 makes the final editorial pass.

| Topic | Baseline section | Future file | Issue |
|---|---|---|---|
| Scope, roles, journeys and glossary | [Why ARGUS](#why-argus), [Scope](#scope), [End-to-end flows](#end-to-end-flows), [Interfaces](#interfaces), [Features](#features), [Roles](#roles), [Glossary](#glossary) | `docs/product/scope.md` | #3 |
| Functional requirements | [Functional requirements](#functional-requirements) | `docs/product/requirements.md` | #4 |
| Non-functional and security requirements | [Non-functional requirements](#non-functional-requirements) | `docs/product/non-functional-requirements.md` | #5 |
| Architecture | [Architecture](#architecture) | `docs/architecture/overview.md` | #6 |
| Identity, data and states | [Data model](#data-model) | `docs/architecture/data-model.md` | #7 |
| Risk engine (single home from the start; #200 adds the default policy v1) | [Risk prioritization](#risk-prioritization) | `docs/architecture/risk-engine.md` | #7 |
| Technology choices | [Technology stack](#technology-stack) | `docs/architecture/technology.md` | #8 |
| Threat model | [Security model](#security-model) | `docs/security/threat-model.md` | #9 |
| REST API and parity | [REST API](#rest-api) | `docs/api/rest-v1.md` | #10 |
| CLI | [CLI](#cli) | `docs/development/cli.md` | #11 |
| Web application and visual identity | [Web application](#web-application) | `docs/product/web.md` | #12 |
| Tests, Definition of Done and release criteria | [Quality and testing](#quality-and-testing) | `docs/development/testing.md` | #13 |
| Architecture decisions | [Architecture decisions](#architecture-decisions) | `docs/architecture/decisions/` | #14 and #15–#44 |
| Contribution rules, session workflow and pull request template | [Contributing](#contributing) | `AGENTS.md`, `CONTRIBUTING.md` | #47 |
| Documentation index and link check | — | `docs/README.md` | #343, #2 |

Documents created later (for example by #71, #89, #163, #187, #200, #308 and #337) add their own row to `docs/README.md` in the same pull request.

## Contributing

ARGUS follows the working standard of [Rukko-Studios/Iron-Veins](https://github.com/Rukko-Studios/Iron-Veins), without an integration branch for now (owner's decision of 16 Dec 2026, ADR-025 #39). The session workflow, the pull request template and the issue standard are written once in `AGENTS.md` and `CONTRIBUTING.md` (#47); until they exist, the map #1 holds them.

- **Branches:** `main` is the only long-lived branch and the integration target. Every issue uses its own branch from an updated `origin/main` (`<prefix>/<subject>-issue-<n>`) and one pull request to `main` with the issue's title and `Refs #n`. Nobody pushes directly to `main`; no force push. The owner reviews and merges; the issue is closed manually once its integration SHA in `main` is recorded.
- **Dependencies** are native blocked-by links and are mandatory. The order in #1 is one valid sequence; the gates #286 and #338 list what each release requires.
- **Priority labels** (`priority:P0–P2`) are **development** priority. They are unrelated to the **risk** priority P0–P4 that ARGUS computes for a finding.
- **Always:** the repository is public — no secret, real data, corporate report or sensitive capture, ever; nothing invented — demo data is always marked; scanners only on authorized roots and targets.

## License and responsible use

ARGUS is licensed under the [GNU Affero General Public License v3.0](LICENSE).

ARGUS is a defensive tool. Use it only on code, systems and applications you own or are explicitly authorized to analyze. It is designed never to scan networks, never to run active DAST and never to change the systems it analyzes. Security issues in ARGUS itself should be reported privately to the repository owner, never in public issues.

## Reference specification

The sections below are the approved baseline of the plan. Each one moves to its own file under `docs/` through the issue named in the [Documentation map](#documentation-map); until then, this is the text the implementation issues cite.

## Interfaces

| Interface | Needs a server | What it is for |
|---|---|---|
| **Web** | yes | React single-page application for daily operation, dashboards, configuration and reports. |
| **CLI — connected mode** | yes | Client of the same API with parity on operational flows (see the [parity table](#web-and-cli-parity)): assets, findings, triage, remediation, reports, administration of users and tokens. |
| **CLI — local mode** (`argus scan`) | no | Runs the same scanner adapters on a developer machine or in CI, prints `table`/`json`, writes a `sarif` document (`cyclonedx` once Syft arrives, #300), applies a **severity or KEV gate evaluated locally** (`--fail-on`) and can upload the results bundle to a server. The result is provisional; the official findings are the server's. |
| **CLI — CI gate** (`argus ci`) | yes | Scans like `argus scan`, uploads with a service token and applies the **server risk policy** (P0–P4, new findings only). Without a reachable server it fails with exit code 5 and never passes silently (#305). |
| **CLI — terminal dashboard** (`argus tui`) | yes | Interactive Textual dashboard to browse the overview and triage findings with the keyboard. |

**Operating modes**
- **Demo:** fictitious organization, assets and owners; synthetic reports and own vulnerable lab projects. Demo data enters **through the same services** (real imports and scans) and is marked as demonstration data. It runs on its **own disposable instance** (separate compose project, database and volumes): a reset recreates that instance and never touches operational data or permanent history. The light demo (imports plus a dated snapshot of public intelligence) works offline; real lab scans need the pinned scanner images already present (#278, #283).
- **Operational:** real assets and results from authorized environments. The first functional release works with report import and local code scanning only — **no network scanning**.

## Planned quick start

> **Not runnable yet.** This is the target experience delivered by #49 (local stack), #274 (CLI artifacts) and #278 (demo instance). When a version runs, the real quick start moves next to [Status](#status).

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

## Roles

| Role | Can |
|---|---|
| **Administrator** | Users, roles, tokens, integrations, scanners, policies (risk, SLA, retention), audit, and everything an Analyst can do. |
| **Security Analyst** | Authorized scans and imports, triage, priority adjustment with justification, remediation, exception requests, reports. |
| **Owner** (developer / asset owner) | See projects and assets assigned to them individually and, when registered as an owner of a business unit, everything in that unit (owner's decision of 16 Dec 2026, ADR-018); receive tasks, update remediation, add evidence, request scans and exceptions. A remediation that spans assets of several owners shows each owner only the assets in their scope. |
| **Viewer** | Read what they are allowed to see. |
| **Risk approver** permission | Granted explicitly (not a role): approve or reject risk acceptance. |
| **Service account** (CI) | Token with minimal scopes: upload results, query the gate. |

## Requirements

Requirement IDs are stable. The **Delivered by** column points to the acceptance issue of the delivery that implements the requirement. Every acceptance issue of milestones 1–6 is a mandatory blocker of the first functional release gate (#286); every acceptance of milestones 7–9, and #286 itself, are mandatory for v1.0 (#338). The map #1 lists both gates.

### Functional requirements

**Identity and access (`IAM`)**

| ID | Requirement | Delivered by |
|---|---|---|
| `RF-IAM-01` | Login with user and password; web session through a secure cookie; logout; idle and absolute expiry. | #65 |
| `RF-IAM-02` | Roles Administrator, Analyst, Owner and Viewer; permissions checked in the backend by resource, action and scope (assigned assets/projects). | #70 |
| `RF-IAM-03` | User management: create, deactivate, change role, reset password, revoke sessions; last-administrator protection. | #70 |
| `RF-IAM-04` | Personal and service tokens with scopes, expiry and revocation, used by the CLI and CI. | #65, #70 |
| `RF-IAM-05` | Specific permission to approve risk acceptance. | #70, #240 |
| `RF-IAM-06` | Optional TOTP MFA, mandatory for administrators when enabled. | #325 |

**Audit (`AUD`)**

| ID | Requirement | Delivered by |
|---|---|---|
| `RF-AUD-01` | Audit sensitive actions (login, roles, tokens, triage, overrides, exceptions, false positives, integrations, exports, scans, imports) with actor, target, redacted before/after, origin (web/cli/ci) and request id. | #77 |
| `RF-AUD-02` | Query, filter and export the audit trail (administrator); insert-only trail. | #77 |

**Organization (`ORG`)**

| ID | Requirement | Delivered by |
|---|---|---|
| `RF-ORG-01` | Configure the organization: name, criticality, exposure and environment scales. | #82 |
| `RF-ORG-02` | Business units and their owners. | #82 |

**Assets (`AST`)**

| ID | Requirement | Delivered by |
|---|---|---|
| `RF-AST-01` | Create, edit and deactivate assets of type server, VM, workstation, application, database, container, image, service, network device, repository and component. | #86 |
| `RF-AST-02` | Asset attributes: name, type, description, addresses, hostname, OS/version, environment, unit, owner, justified criticality, exposure, tags, state, source, creation and last observation. | #86 |
| `RF-AST-03` | Multiple identifiers (IP, hostname, FQDN, MAC, external scanner ID, image digest, repository URL, PURL) with an observation period. | #86 |
| `RF-AST-04` | Identity reconciliation (DHCP, NAT, duplicate hostnames, ephemeral instances, multiple IPs) with a human review queue for ambiguous cases; audited merge/split. | #86 |
| `RF-AST-05` | Relations between assets (part of, runs on, instance of image). | #86 |
| `RF-AST-06` | Asset observation history per source and date. | #86 |
| `RF-AST-07` | Asset risk view: open, critical, KEV, highest priority, pending, overdue, last scan, coverage and an explainable aggregated indicator. | #209, #234 |

**Projects and repositories (`PRJ`)**

| ID | Requirement | Delivered by |
|---|---|---|
| `RF-PRJ-01` | Register projects: name, description, main language, framework, owner, tags, criticality, environment, state. | #93 |
| `RF-PRJ-02` | Attach local repositories inside authorized roots, check access and define the analyzed branch. | #93 |
| `RF-PRJ-03` | Detect languages, manifests and lockfiles without executing anything from the repository. | #93 |
| `RF-PRJ-04` | Record revisions (commit, branch, author, date) and the history of analyses and vulnerabilities per commit. | #93, #229 |
| `RF-PRJ-05` | Per-project analysis configuration: scanners, rules, included/excluded paths and limits. | #100 |
| `RF-PRJ-06` | Import, validate and version custom Semgrep rules, recording origin and hash, without running embedded code. | #100 |
| `RF-PRJ-07` | Authorized GitHub repositories: metadata, selection, commits and per-commit scans. | #301 |

**Scans and scanners (`SCN`)**

| ID | Requirement | Delivered by |
|---|---|---|
| `RF-SCN-01` | Create a scan from the web, CLI, CI or a schedule for a project/revision with selected tools. | #105 |
| `RF-SCN-02` | States CREATED, QUEUED, PREPARING, RUNNING, PARSING, NORMALIZING, CORRELATING, COMPLETED and terminal FAILED, CANCELLED, TIMED_OUT, PARTIAL_SUCCESS. | #105 |
| `RF-SCN-03` | Execution in workers with bounded concurrency, timeouts, cancellation, controlled retries and temporary file cleanup. | #105, #112 |
| `RF-SCN-04` | Record per tool: version, rules/database, duration, status, logs, coverage and error. | #105 |
| `RF-SCN-05` | One failing tool does not invalidate the valid results of the others; explicit consolidated status. | #105 |
| `RF-SCN-06` | Progress and logs visible on the web and in the CLI (`--follow`). | #105 |
| `RF-SCN-07` | SAST with Semgrep Community Edition. | #118 |
| `RF-SCN-08` | SCA with OSV-Scanner: direct and transitive dependencies, affected and fixed versions when available. | #133 |
| `RF-SCN-09` | Secrets with Gitleaks over the directory and Git history, according to the configured scope. | #139 |
| `RF-SCN-10` | Trivy over authorized local images, filesystems and supported configuration. | #290 |
| `RF-SCN-11` | SBOM with Syft in CycloneDX JSON. | #295 |
| `RF-SCN-12` | Baseline/passive DAST with OWASP ZAP on an authorized target. | #316 |
| `RF-SCN-13` | Scanner status: version, image, database and health. | #105 |

**Import (`IMP`)**

| ID | Requirement | Delivered by |
|---|---|---|
| `RF-IMP-01` | Upload with size limit, hash, format and version detection. | #149 |
| `RF-IMP-02` | Formats: Trivy JSON, Greenbone/OpenVAS report XML, SARIF 2.1.0, CycloneDX, generic CSV and JSON and the CLI results bundle. | #156, #160, #165, #170 |
| `RF-IMP-03` | Preview and field mapping for CSV/JSON with reusable templates. | #165 |
| `RF-IMP-04` | Idempotency: re-importing the same report does not duplicate findings. | #149 |
| `RF-IMP-05` | Per-record errors without invalidating the batch, with a view of the problems. | #149 |
| `RF-IMP-06` | Import record: source, file, hash, format version, date, owner, total, valid, rejected, errors, result. | #149 |
| `RF-IMP-07` | Attach imported records to assets through the identity resolver. | #149 |
| `RF-IMP-08` | Authenticated read access to Greenbone reports over GMP, without starting scans. | #309 |

**Findings (`FND`)**

| ID | Requirement | Delivered by |
|---|---|---|
| `RF-FND-01` | Normalized finding model (project/asset, scan, tool, type, title, description, severities, confidence, CWE/CVE/GHSA/OSV, file, line, component, evidence, references, status, priority, dates, commit, history) preserving the original. | #123 |
| `RF-FND-02` | Normalized and original severity, and confidence. | #123 |
| `RF-FND-03` | Deterministic fingerprint per finding type, resistant to line changes. | #123 |
| `RF-FND-04` | Correlation of equivalent/related detections across sources, with human review of ambiguous cases and without deleting evidence. | #144 |
| `RF-FND-05` | Listing with filters (severity, priority, type, tool, status, owner, asset, project, KEV, EPSS, CWE, dates), search, sorting and pagination. | #128 |
| `RF-FND-06` | Detail with evidence, location, numbered snippet, rule, description, impact, recommendation, references, history and origin. | #128 |
| `RF-FND-07` | Dependency views (package, version, ecosystem, advisory, fixed versions, direct/transitive) and masked secret views. | #133, #139 |
| `RF-FND-08` | First and last observation and identifying commit. | #123 |

**Vulnerability management (`VM`)**

| ID | Requirement | Delivered by |
|---|---|---|
| `RF-VM-01` | States NEW, CONFIRMED, IN_PROGRESS, FIXED_PENDING_VERIFICATION, VERIFIED_FIXED, FALSE_POSITIVE, ACCEPTED_RISK, REOPENED with validated transitions. | #212 |
| `RF-VM-02` | Owner, comments, justifications, due date, commit links, references and state history. | #212, #234 |
| `RF-VM-03` | Audited bulk actions. | #212 |
| `RF-VM-04` | Disappearing from a partial or failed scan never closes a finding. | #212 |
| `RF-VM-05` | Regression: a fixed finding that reappears returns as REOPENED and notifies. | #212, #255 |

**Intelligence (`INT`)**

| ID | Requirement | Delivered by |
|---|---|---|
| `RF-INT-01` | CISA KEV: sync the official feed, date added, published data and history. | #175 |
| `RF-INT-02` | EPSS: score, percentile, date, model version and history; batch load from the daily CSV and point lookups through the API. | #179 |
| `RF-INT-03` | CVE/NVD: description, dates, references, CWEs, affected products/versions, CVSS 3.1/4.0 metrics per source, state (rejected/updated), with CVE Program fallback. | #183 |
| `RF-INT-04` | OSV: package advisories, aliases, affected ranges and fixed versions. | #189 |
| `RF-INT-05` | CWE catalog and mapping to the OWASP Top 10. | #189 |
| `RF-INT-06` | Per-value provenance (source, retrieval, publication, state), cache and offline operation with a visible date. | #192 |
| `RF-INT-07` | Rate limiting, backoff, integrity and history of relevant changes (e.g. added to KEV, CVSS changed). | #192 |
| `RF-INT-08` | Divergence between sources preserved and shown, never silently resolved. | #183 |

**Risk (`RSK`)**

| ID | Requirement | Delivered by |
|---|---|---|
| `RF-RSK-01` | Deterministic, versioned risk engine considering CVSS, EPSS, KEV, criticality, exposure, environment, impact, fix availability, exploitation, compensating controls, confidence and service context. | #197 |
| `RF-RSK-02` | Output in configurable levels (P0 Emergency to P4 Low) with a text explanation, factors and data gaps. | #197 |
| `RF-RSK-03` | Distinguish zero, unknown, unavailable and not applicable. | #197 |
| `RF-RSK-04` | Configurable, versioned policies, validated and simulated before activation. | #204 |
| `RF-RSK-05` | Manual override with previous and new priority, author, justification, date and history. | #204 |
| `RF-RSK-06` | Compare CVSS-only priority with contextual priority, showing the reason for the difference. | #204 |
| `RF-RSK-07` | Recalculate when data changes (KEV, EPSS, asset, policy, status), recording a new assessment. | #197 |
| `RF-RSK-08` | Explainable aggregated indicator per asset/project, labeled as an internal indicator. | #209 |
| `RF-RSK-09` | No fictitious CVSS for SAST; the presence of a CVE does not imply exploitability. | #197 |

**Remediation (`REM`)**

| ID | Requirement | Delivered by |
|---|---|---|
| `RF-REM-01` | Remediation with title, description, findings and assets, owner, priority, due date, status, instructions, evidence, history, comments, completion and validation. | #217 |
| `RF-REM-02` | States OPEN, TRIAGED, ASSIGNED, IN_PROGRESS, MITIGATION_APPLIED, PENDING_VERIFICATION, VERIFIED_FIXED, ACCEPTED_RISK, FALSE_POSITIVE, REOPENED. | #217 |
| `RF-REM-03` | Evidence: new result, version upgrade, configuration change, commit, mitigation, technical comment. | #217 |
| `RF-REM-04` | Upgrade suggestion based on the fixed version reported by the source, citing it. | #133, #217 |
| `RF-REM-05` | Grouping suggestion (e.g. one upgrade fixing several CVEs). | #217 |

**Verification (`VER`)**

| ID | Requirement | Delivered by |
|---|---|---|
| `RF-VER-01` | Verify a fix by comparing before/after observations with equivalent coverage. | #224 |
| `RF-VER-02` | Outcomes VERIFIED_FIXED, STILL_PRESENT, INCONCLUSIVE, SCAN_FAILED, NOT_REASSESSED, COVERAGE_CHANGED, NEW_RELATED, NEEDS_MANUAL_REVIEW. | #224 |
| `RF-VER-03` | Authorized manual validation with justification. | #224 |
| `RF-VER-04` | Compare scans, imports and commits: new, resolved, persistent and inconclusive. | #229 |

**SLA (`SLA`)**

| ID | Requirement | Delivered by |
|---|---|---|
| `RF-SLA-01` | SLA policies by priority, environment, criticality, asset type and unit; calendar or business days. | #234 |
| `RF-SLA-02` | Due-date calculation recording the applied policy; due-date changes audited, no silent retroactivity. | #234 |
| `RF-SLA-03` | Alerts before the due date, overdue items, escalation and statistics. | #234, #255 |
| `RF-SLA-04` | The KEV due date shown as a reference, not as an obligation. | #175 |

**Exceptions (`EXC`)**

| ID | Requirement | Delivered by |
|---|---|---|
| `RF-EXC-01` | Risk acceptance: request, approve/reject with the specific permission, justification, compensating controls and expiry. | #240 |
| `RF-EXC-02` | Expiry returns the finding to the flow, notifies and requires reassessment. | #240, #255 |
| `RF-EXC-03` | False positive with reason, analyst, evidence, scope and optional expiry. | #245 |
| `RF-EXC-04` | Explicit distinction between false positive, inconclusive, accepted risk and fixed. | #245 |

**Automation (`AUT`)**

| ID | Requirement | Delivered by |
|---|---|---|
| `RF-AUT-01` | Routine schedule: KEV, EPSS, NVD, offline scanner databases, risk recalculation, SLA, expirations, retention, reports and recurring scans. | #249 |
| `RF-AUT-02` | Jobs with queue, timeout, retry, idempotency, logs, history and audit. | #249 |
| `RF-AUT-03` | No automation changes external systems or production. | #249 |

**Notifications (`NTF`)**

| ID | Requirement | Delivered by |
|---|---|---|
| `RF-NTF-01` | In-app, webhook (allowlist and signature) and optional SMTP channels. | #255 |
| `RF-NTF-02` | Types: new critical, KEV on a known asset, upcoming due date, overdue SLA, priority change, verified fix, reopened, integration failure; preferences per type/severity; deduplication and aggregation. | #255 |

**Reports (`RPT`)**

| ID | Requirement | Delivered by |
|---|---|---|
| `RF-RPT-01` | Technical report: scope, period, project/assets, repository/commit, tools, results, classification, CVSS/EPSS/KEV, evidence, references, fixes, owners, due dates, history, limitations. | #265 |
| `RF-RPT-02` | Executive report: summary, counts, distribution by priority, risks and critical systems, fixes and SLA, evolution, recommendations, limitations. | #265 |
| `RF-RPT-03` | HTML, JSON and CSV formats; PDF afterwards. | #265, #322 |
| `RF-RPT-04` | Comparison between versions and periods and fix history. | #265 |
| `RF-RPT-05` | Reports without secrets, without full source code and protected against CSV injection. | #265 |
| `RF-RPT-06` | Asynchronous generation, history, download and scheduling through the web and the CLI. | #265 |

**Dashboards and analytics (`ANL`)**

| ID | Requirement | Delivered by |
|---|---|---|
| `RF-ANL-01` | Overview: assets, monitored assets, projects, recent scans, open, critical, KEV, pending, overdue SLAs, distribution, trends, top priorities, source and scanner status. | #260 |
| `RF-ANL-02` | Analytics: open, fixed, reopened, new, recurring, KEV, by priority/asset/area, mean and median MTTR, SLA met/missed, assets without recent analysis, period comparison. | #260 |
| `RF-ANL-03` | Snapshots for trends separating real reduction from coverage loss. | #260 |

**SBOM (`SBM`)**

| ID | Requirement | Delivered by |
|---|---|---|
| `RF-SBM-01` | Generate SBOMs with Syft and import CycloneDX, linked to project/asset and commit. | #295 |
| `RF-SBM-02` | Component inventory: PURL, version, license, origin, direct/transitive. | #295 |
| `RF-SBM-03` | Compare SBOMs (added, removed, changed) and export. | #295 |

**DAST (`DST`)**

| ID | Requirement | Delivered by |
|---|---|---|
| `RF-DST-01` | Authorized DAST target: lab environment, base URL, allowed hosts, authorizing owner and expiry. | #312 |
| `RF-DST-02` | Scope validation with SSRF protection: pinned DNS, blocking of networks outside the lab, controlled redirects. | #312 |
| `RF-DST-03` | Request and time limits; baseline/passive only. | #316 |
| `RF-DST-04` | Import and normalize alerts with evidence and an activity log. | #316 |

**GitHub and CI/CD (`GH`)**

| ID | Requirement | Delivered by |
|---|---|---|
| `RF-GH-01` | Connect GitHub with a least-privilege credential and show the connection state. | #301 |
| `RF-GH-02` | CI/CD gate through the CLI (exit code by policy, new findings only, SARIF) with upload through a service token. | #305 |
| `RF-GH-03` | Economical workflows for this repository (cancel redundant runs, path filters, heavy suites manual/scheduled). | #45, #61 |

**CLI (`CLI`)**

| ID | Requirement | Delivered by |
|---|---|---|
| `RF-CLI-01` | Installation through `uv tool`/`pipx`, server profiles and the token in the system keyring. | #274 |
| `RF-CLI-02` | Parity with the web on operational flows (see the [parity table](#web-and-cli-parity)). | #57, #286 |
| `RF-CLI-03` | Outputs `table`, `json`, `csv`, `sarif`, `cyclonedx`; `--quiet`, `--no-color`; documented exit codes. | #170, #274, #295 |
| `RF-CLI-04` | Local mode without a server: scan, severity/KEV gate and optional KEV/EPSS enrichment from a local cache. | #170, #192 |
| `RF-CLI-05` | Interactive TUI dashboard to browse and triage. | #271 |
| `RF-CLI-06` | Help text in Brazilian Portuguese and shell completions. | #274 |

**Demonstration (`DMO`)**

| ID | Requirement | Delivered by |
|---|---|---|
| `RF-DMO-01` | Demo mode with a fictitious organization and seven scenarios (severe but barely exposed, exposed KEV, recurring, overdue SLA, fix, false positive, accepted risk) through the real services. | #278 |
| `RF-DMO-02` | Lab of own vulnerable projects (Python, JS/TS, Java, C#) and an isolated DAST web app, never exposed. | #283, #316 |
| `RF-DMO-03` | Reproducible end-to-end demonstration flow on web and CLI. | #286 |

**Administration (`ADM`)**

| ID | Requirement | Delivered by |
|---|---|---|
| `RF-ADM-01` | Configurable retention policy with automatic cleanup. | #249 |
| `RF-ADM-02` | Integrations page: GitHub, scanners, SMTP, webhooks, connection state and settings. | #301 |
| `RF-ADM-03` | Documented and tested backup and restore. | #334 |

### Non-functional requirements

Numeric targets are initial and can be revised through an ADR. **Verified in** names the issues that must produce the evidence; the acceptance issue of each delivery records it.

**Security**

| ID | Requirement | Verified in | Evidence |
|---|---|---|---|
| `RNF-SEC-01` | Passwords with Argon2id; rate limiting and progressive lockout at login; no user enumeration. | #65, #67, #328 | Authentication criteria checked in one report per interface. |
| `RNF-SEC-02` | Session: HttpOnly, Secure, SameSite=Strict cookie, rotation at login, CSRF token on write methods. | #65, #67, #68 | Session lifetimes and the refusal of writes without CSRF recorded. |
| `RNF-SEC-03` | Opaque tokens stored as hashes, with scope and expiry; never logged. | #65, #69, #73 | Validity and revocation of personal and service tokens shown; tokens absent from logs. |
| `RNF-SEC-04` | Backend authorization on every route (deny by default), including IDOR protection, covered by a matrix test. | #70, #76 | Matrix coverage published per route, role and scope. |
| `RNF-SEC-05` | Strict input validation (Pydantic), parameterized ORM, no SQL built from strings. | #51, #58, #62 | Input contracts and persistence conventions reviewed in every module. |
| `RNF-SEC-06` | Never use a shell: processes with list arguments and an allowlist of tools/flags; paths validated by realpath inside the root, no symlink escape. | #93, #112 | Execution and reading rules demonstrated per mode. |
| `RNF-SEC-07` | Uploads: size limit, content-based type, XML through defusedxml (XXE, billion laughs), archives with limits on entries, compression ratio and paths (zip slip), streaming processing. | #149, #152 | Limits per format and the result of the abuse tests recorded. |
| `RNF-SEC-08` | SSRF: egress only through one egress guard and an allowlist (intelligence sources, GitHub, registered webhooks, the configured SMTP and GMP hosts, scanner database and image downloads), DNS resolved and validated, no redirect outside. | #346, #255, #301, #312 | Allowed destinations documented per integration, including SMTP, GMP and scanner database downloads. |
| `RNF-SEC-09` | XSS: React escaping, `dangerouslySetInnerHTML` forbidden, sanitized Markdown, strict CSP, autoescaped HTML reports; scanner messages treated as untrusted text. | #131, #214, #267, #328 | The same rendering policy verified on every output. |
| `RNF-SEC-10` | CSV injection: cells starting with `= + - @ \t \r` neutralized in every export. | #81, #92, #132, #267 | One shared test suite applied to every tabular export. |
| `RNF-SEC-11` | Integration credentials encrypted (AES-256-GCM) with the key outside the database and documented rotation; an old key version is kept, disabled for writing, until the backups encrypted with it expire. | #350, #302, #334 | Rotation procedure and recovery result recorded. |
| `RNF-SEC-12` | Detected secrets never persisted: HMAC for deduplication, masked preview, absent from logs, reports and notifications. | #139, #170, #255, #265, #322 | The canary test repeated on the inputs and outputs of each delivery. |
| `RNF-SEC-13` | Scanner isolation: ephemeral containers without network (except the DAST lab), read-only root, non-root user, `cap-drop ALL`, `no-new-privileges`, limits on CPU, memory, processes, time and output size; no ARGUS secret inside the sandbox; no container socket in an exposed service. | #112, #170, #316 | Exceptions and guarantees stated per environment, local mode included. |
| `RNF-SEC-14` | The analyzed repository is untrusted: never run build, install, hooks, submodules or LFS filters; analysis over a commit snapshot. | #93, #113 | Revision reproducibility and the limit of included content proven. |
| `RNF-SEC-15` | Scanner output and imported reports are untrusted: size limit, schema validation, tolerant parsing, field truncation. | #120, #124, #149 | Discard, truncation and partial-coverage rules recorded per reader. |
| `RNF-SEC-16` | Security headers (CSP, HSTS with TLS, nosniff, Referrer-Policy, frame-ancestors none) and CORS restricted to the web origin. | #51, #328 | Published configuration compared with the intended policy. |
| `RNF-SEC-17` | Rate limiting per IP, user and token on authentication, upload and expensive endpoints. | #67, #151, #268, #328 | Limits and expected responses defined for expensive operations, not only login. |
| `RNF-SEC-18` | Structured logs without PII or secrets (redaction by key and pattern). | #51, #78, #336 | Audit fields kept apart from telemetry; examples of each category verified. |
| `RNF-SEC-19` | Supply chain of ARGUS itself: locked dependencies, images by digest, signature/checksum verification, GitHub Actions pinned by SHA, scanning of its own repository. | #61, #115, #341 | Resolved versions, provenance evidence and review tied to the same artifact. |
| `RNF-SEC-20` | No code, secret or finding sent to external services; external lookups only with public identifiers (CVE, PURL). | #29, #43, #255, #308 | What may leave per channel enumerated; external notifications reconciled with the data policy. |

**Privacy, quality, operations, performance, usability, portability and license**

| ID | Requirement | Verified in | Evidence |
|---|---|---|---|
| `RNF-PRIV-01` | Data minimization and configurable retention; demo data always fictitious. | #249, #253, #278 | Retention per data class, preserved history and demo isolation demonstrated. |
| `RNF-QUA-01` | Static typing: mypy strict for Python and strict TypeScript. | #46, #62 | The strict configuration covers every planned package. |
| `RNF-QUA-02` | Minimum coverage: `packages/core` ≥ 90%, server ≥ 80% (line coverage from coverage.py with branch measurement on, per package); the risk engine has 100% of rules covered by a case table. | #62, #203, #339 | Coverage report per package and the risk case table. |
| `RNF-QUA-03` | Lint and formatting (ruff, ESLint, Prettier) block CI. | #48, #62 | CI fails on each mandatory format and lint check. |
| `RNF-QUA-04` | Reviewable Alembic migrations, reversible when possible. | #52, #339 | Migration from scratch, upgrade from the previous version and declared reversibility reviewed. |
| `RNF-OPS-01` | Starts with `docker compose` on a development machine (16 GB RAM); demo mode without heavy scanners. | #49, #56, #278 | Machine capacity, active services and peak usage of the light mode recorded. |
| `RNF-OPS-02` | Configuration through the environment (12-factor), complete `.env.example`, secrets through variables or files. | #45, #46, #50, #51 | Clean install from `.env.example` with the documented minimal configuration. |
| `RNF-OPS-03` | Health checks (liveness/readiness) for API, database, Redis, workers and runner; Prometheus metrics; JSON logs with `request_id`/`job_id`. | #49, #112, #336 | Essential and optional components measured, including an unavailable runner. |
| `RNF-OPS-04` | A failing external source never takes the product down; the last data is shown with its date. | #192, #196 | A source unavailable before and after its first valid sync shown differently. |
| `RNF-OPS-05` | Timestamps in UTC in the database; displayed in the user's time zone. | #52, #236, #332 | UTC round trip and display in the chosen time zones proven. |
| `RNF-PERF-01` | Paginated finding listing with p95 < 500 ms for 100k findings (initial target): first and middle pages, real default sort, Owner permissions, combined filters and a concurrent recalculation. | #128, #129, #202, #286, #338 | Measurement following the performance protocol. |
| `RNF-PERF-02` | Import of 50k records in < 2 min, measured from the end of the upload to the final import record, with worker peak memory ≤ 512 MiB (streaming). | #149, #153, #286, #338 | Measurement following the performance protocol, with peak memory. |
| `RNF-PERF-03` | Scan of the lab projects (≤ 50k lines) with Semgrep, OSV-Scanner and Gitleaks in < 5 min on a warm cache (images pulled, scanner databases synced); the cold run is recorded separately. | #283, #286, #338 | Cold and warm runs measured separately, following the protocol. |
| `RNF-UX-01` | Brazilian Portuguese by default with an i18n structure; English complete before v1.0. | #54, #332 | pt-BR by default, switch to English and missing keys checked. |
| `RNF-UX-02` | WCAG 2.2 AA accessibility on the main pages. | #12, #54, #331 | Automated checks plus a manual review of navigation, reading and contrast. |
| `RNF-UX-03` | Responsive: usable from 360 px, optimized for ≥ 1280 px. | #54, #333 | List of pages verified at 360 px and from 1280 px. |
| `RNF-UX-04` | Empty, loading and error states on every screen; never a made-up number. | #54, #330 | Empty, loading, partial and error states verified per screen. |
| `RNF-CLI-01` | CLI on Linux and macOS; Windows best effort in connected mode. | #274, #275 | Installation results kept per system; Windows limits declared. |
| `RNF-LIC-01` | Dependencies compatible with AGPL-3.0; Semgrep Registry rules never redistributed. | #8, #40, #341 | Inventory actually redistributed, its origin and the license review evidence. |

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
├── scripts/  docs/  .github/
```

`packages/core` and `packages/scanners` are used by the server **and** by the local CLI, so normalization is the same everywhere — but the server always renormalizes what it receives.

### Server modules

Each module has `domain` (or uses `argus_core`), `service` (use cases), `repository` (SQLAlchemy), `api` (router + schemas) and `jobs`. Modules only talk through services; no module reads or writes another module's tables, and an architecture test enforces it (#46, run in CI by #62). The application service that handles a request or job opens and commits the transaction; the module services it calls join that transaction and never commit on their own. Cross-module reads are **batched** (`get_many(ids)`), never one call per row; when a screen still needs data from several modules at scale, one module owns a read projection with a documented refresh, an accepted lag shown to the reader, and a rebuild command; only the owning module's consumer updates it from outbox events (#129). Side effects (notify, recalculate risk, verify) leave through a **transactional outbox** of domain events created in the foundation (#344): the event is written in the same transaction as the change, delivered at least once to each consumer, which records the event id it applied, so a repeated delivery has exactly one observable effect per consumer.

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
| `ScannerAdapter` | `build_spec(target, config) -> ExecutionSpec` (image, fixed argv, mounts, network policy, limits, outputs); `parse(outputs) -> Iterator[Observation]`; `coverage(outputs) -> Coverage`; `version()` |
| `ScanExecutor` | `run(spec) -> ExecutionResult` — `ContainerExecutor` (server and CLI, #114) and `NativeExecutor` (CLI local mode only, #171) |
| `FindingImporter` | `detect(sample) -> confidence`; `parse(stream, mapping) -> Iterator[Observation \| RecordError]` |
| `FindingNormalizer` | raw data → normalized observation (severity, identifiers, location) |
| `AssetResolver` | identifiers → asset (`exact`, `probable`, `ambiguous`, `new`) |
| `RepositoryProvider` | `resolve(ref)`, `list_commits()`, `snapshot(commit, destination)` — local and GitHub |
| `IntelligenceProvider` | `sync(window)`, `lookup(ids)`, `freshness()`, `availability()` and the edition of the data returned — KEV, EPSS, NVD, CVE, OSV, CWE; contract and sync-run record in #349 |
| `RiskScoringEngine` | `evaluate(inputs, policy) -> Assessment` (deterministic, pure) |
| `RemediationService` | lifecycle, links, suggestions |
| `NotificationProvider` | `send(notification)` — in-app, webhook, SMTP |
| `ReportExporter` | `render(data, format)` — HTML, JSON, CSV, PDF |
| `EgressGuard` | the only outbound path of the server, per protocol: `request(purpose, method, url)` for HTTP(S) and `connect(purpose, host, port)` for TLS connections (SMTP, GMP); allowlist per purpose, DNS resolved once and pinned, private and metadata ranges blocked, redirects kept in scope (#346); DAST adds its own lab policy on top (#314) |
| `OutboxPublisher` | `publish(event)` inside the caller's transaction; the dispatcher records delivery per event and consumer, retries only the consumers that failed, and each consumer is idempotent by event id (#344) |
| `RoutineCatalog` | `register(routine)` — each module declares its routines in code (name, default schedule, timeout, retry; #252). The `Schedule` table stores the agenda and `AutomationRun` the run history (#250); `rq cron`, fed by the table, is the only trigger (#251). Until #251, the KEV routine of #177 is a static `rq cron` entry of the cron service (#53). |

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
  R-->>W: status, duration, exit code, version (job result in Redis; the runner never touches the database)
  W->>W: records the tool execution and its cleanup
  W->>W: PARSING → NORMALIZING → CORRELATING
  W->>A: COMPLETED / PARTIAL_SUCCESS / FAILED / TIMED_OUT
  W->>W: workspace cleanup; raw output kept as an artifact with retention
```

The request that creates a scan writes the scan and an outbox event in one transaction; if a process stops between the database write and the enqueue, the dispatcher enqueues it again, and every job is idempotent by scan and stage (#344, #108).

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

- **Late cancellation:** a cancel request is honored in any state before CORRELATING; once correlation starts writing findings the scan runs to its end and the request is answered with `409` and the final state. Repeating a cancel request is idempotent (#107, #109).
- **Partial and total failure:** PARTIAL_SUCCESS when at least one tool succeeded and another failed or timed out; FAILED when every tool failed or when normalization or correlation failed. TIMED_OUT is reserved for the scan-level deadline; a single tool that times out is recorded on its `ScannerExecution`.

**Finding states:** NEW, CONFIRMED, IN_PROGRESS, FIXED_PENDING_VERIFICATION, VERIFIED_FIXED, FALSE_POSITIVE, ACCEPTED_RISK, REOPENED.
**Remediation states:** OPEN, TRIAGED, ASSIGNED, IN_PROGRESS, MITIGATION_APPLIED, PENDING_VERIFICATION, VERIFIED_FIXED, ACCEPTED_RISK, FALSE_POSITIVE, REOPENED. Remediation changes propagate to linked findings through documented rules. A remediation closes when every linked finding is VERIFIED_FIXED, ACCEPTED_RISK or FALSE_POSITIVE; its final state is VERIFIED_FIXED if any finding was verified fixed, otherwise ACCEPTED_RISK if any was accepted, otherwise FALSE_POSITIVE, and each finding keeps its own outcome (#217).
**Verification outcomes:** VERIFIED_FIXED only when an execution with equivalent coverage (same asset, tool, scope and success) no longer observes the finding; otherwise STILL_PRESENT, INCONCLUSIVE, SCAN_FAILED, NOT_REASSESSED, COVERAGE_CHANGED, NEW_RELATED or NEEDS_MANUAL_REVIEW.

**Verification precedence** (#226). The reassessing execution is the most recent execution covering the finding's scope whose observed time is after the fix was recorded (the remediation reached MITIGATION_APPLIED or the fix commit); older executions never decide. First match wins: NEEDS_MANUAL_REVIEW if a manual validation and the automatic result disagree (an automatic result never silently overwrites a manual decision) → STILL_PRESENT if the reassessing execution observed the fingerprint, even if partial → SCAN_FAILED if it failed → COVERAGE_CHANGED if tool, version, rules/database or scope are not equivalent (unknown counts as not equivalent) → NEW_RELATED if a related fingerprint appeared → INCONCLUSIVE if it was partial for this scope → NOT_REASSESSED if no execution has covered the scope since the fix → VERIFIED_FIXED.

**State precedence.** A finding has a **workflow status** (the states above), at most one **active decision** (an unexpired risk acceptance or false-positive decision) and its **latest verification result**; a remediation has its own status. Only the finding state machine (#213) writes the workflow status, applying these rules in order:
1. An active false-positive decision that covers the fingerprint keeps FALSE_POSITIVE; a new observation is recorded but reopens only if the evidence condition of the decision changed (#247).
2. An active risk acceptance keeps ACCEPTED_RISK until it expires or is revoked; then the finding returns to CONFIRMED and is reassessed — unless a verification after the acceptance proved the fix, in which case it becomes VERIFIED_FIXED: the most recent proven fix holds until later evidence (#240).
3. A new observation after VERIFIED_FIXED reopens the finding (REOPENED) — a regression.
4. VERIFIED_FIXED only comes from a verification result, never from a remediation status alone (#224).
5. FIXED_PENDING_VERIFICATION when the linked open remediations reached MITIGATION_APPLIED or PENDING_VERIFICATION; when two remediations cover the same finding and only one finishes, the finding follows the least advanced open one (#219).
6. Disappearing from a partial or failed execution never changes the status (`RF-VM-04`).

Events apply in the order of their **observed time**; a late event never overrides a newer decision and is kept in the history. Two decisions with the same instant apply in the order they were recorded (database sequence). A decision that expires while an execution is being processed is evaluated at the observed time of each observation.

### Networks and trust

- `edge`: `web`. `backend`: `web` (proxy only), api, worker, cron, postgres, redis. `sandbox`: runner and redis. Scanner containers: `--network none`. DAST: an internal `dast-lab` network with ZAP and the lab web app, without a route outside.
- Scanner vulnerability databases (OSV offline, Trivy DB) are downloaded by a dedicated networked job and mounted read-only into the scanners.
- Server egress goes only through the shared egress guard (#346): allowlist, DNS resolved once and validated, private and metadata ranges blocked, redirects kept in scope. Allowed destinations: the intelligence sources (KEV, EPSS, NVD, CVE Program, OSV, CWE), GitHub, registered webhooks, the configured SMTP server, the configured Greenbone GMP host, scanner database downloads (`scanner-db-sync` jobs), the optional Semgrep Registry sync (#348) and the container registry for pinned scanner images. Nothing else, and never from inside a scanner container.

### Observability

JSON logs (structlog) with `request_id`, `job_id`, `scan_id`; Prometheus metrics at `/metrics` (queues, latency, enrichment failures, last synchronizations); `/health/live` and `/health/ready`; a health page on the web and `argus status` in the CLI. Prometheus and Grafana are optional. Readiness depends only on the **essential** components (api, PostgreSQL, Redis, worker heartbeat); **optional** components (runner and scanners, DAST lab, SMTP, Greenbone, each intelligence source) report `ok`, `degraded`, `disabled` or `unavailable` without failing readiness, so turning an optional profile off never marks the product as down (#49, #336).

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
- `Finding.asset_id` is mandatory; `vulnerability_id` is optional (SAST, secrets and DAST may have no CVE). An observation whose asset is ambiguous keeps `finding_id` empty and waits in `AssetIdentityReview`; it becomes part of a finding only after the decision (#90, #127).
- A source result that cites several CVEs (a Greenbone NVT, a SARIF rule) is **one** finding: `vulnerability_id` points to the source's own catalog entry (for example the NVT OID) and the cited CVEs are linked to it through `VulnerabilityRelation`. A relation is not an alias: aliases are names of the same vulnerability (CVE, GHSA, OSV ID), related CVEs are distinct vulnerabilities cited by one result. KEV, EPSS and CVSS inputs come from the worst related CVE, named in the explanation; counts by CVE use these links and never multiply findings (#161, #198).
- `Observation` has exactly one origin: `scanner_execution_id` or `import_job_id` (a `CHECK` requires one and only one). There are no manual observations: a manual validation is a `VerificationResult` (#227), not an observation. It stores `fingerprint`, the size-limited original and the normalized fields.
- **Identity:** identifiers are **strong** (image digest, repository URL, PURL, external scanner ID inside its source namespace, MAC) or **weak** (IP, hostname, FQDN). Only an active strong identifier is unique per type, value and source namespace; weak identifiers can be shared by several assets at the same time and never force a merge — conflicts go to the review queue. Merge and split are reversible and keep origin, decisions and counts. When a merge makes two findings share `(asset_id, fingerprint)`, the finding of the absorbed asset is marked `merged_into` the surviving one: it keeps its observations, decisions and history, leaves the open counts and the unique index, and new observations go to the surviving finding. Undoing the merge clears `merged_into` and moves back the observations received in between whose identifiers resolve to the restored asset (#19, #90, #125, #127).
- A repository can be linked to several projects (`ProjectRepository`, with link history). A scan runs in the context of one project and uses that project's configuration; its findings belong to the repository asset, so organization totals count each finding once whatever the number of projects, and project totals are views over the linked repositories (#94, #210).
- **Time:** every observation stores `observed_at` (when the source saw it), `received_at`, `processed_at` and the parser or mapping version. `first_seen` is the earliest `observed_at` known and moves back when a late, older report arrives, while `created_at` keeps when ARGUS registered the finding; `last_seen` never moves backwards. Reprocessing an identical file records an audit receipt, not a new measurement. A late file goes to history, recalculates the daily snapshots of the days it touches (#261) and the durations derived from them (#260), and never overrides a newer state or decision (#127, #149, #150).
- `RiskAssessment` stores a snapshot of its inputs, `policy_version`, priority, CVSS-only priority, factors, explanation and gaps; it is never overwritten.
- `RiskAcceptance` keeps one row per request (history) and at most one active row per finding (partial unique index); `expires_at` is mandatory and capped by policy. A finding has at most **one active decision of either kind**: requesting a risk acceptance while a false-positive decision is active, or the reverse, is refused until the active one ends (#241, #246). `FalsePositiveDecision` records its scope (finding, fingerprint or rule + path, inside one project or repository) and the rule version it judged.
- `SLAClock` records the applied policy; due dates only change through `DueDateChange` with a justification.
- A generated `Report` stores its file and its frozen data (filters, reference instant, policy versions and totals). While the file is retained, downloading it is the reproduction; after it expires, the frozen data and totals remain and a new generation is a new report with its own instant, never a copy of the old one (#266, #268, #253).
- **Minimization comes first:** secret values are replaced by an HMAC (computed on the server with the instance pepper) and a masked preview before anything is stored — raw artifacts, logs, CLI bundles and imported reports included (#33, #141, #172). A secret that arrives already masked in a CLI bundle has no instance HMAC; its identity is limited and a match with a server-scanned secret is only proposed for review (ADR-019). For every other class the retention policy defines what is kept, for how long and what remains:

| Class | Kept while retained | Kept after expiry |
|---|---|---|
| Raw artifact (scanner output, uploaded report) | the minimized file, hash, size, format version | hash, size, format version, source and the normalized fields extracted |
| Observation original (`raw` JSONB) | size-limited original | normalized fields, fingerprint, source and execution reference |
| Code snippet evidence | numbered snippet without secrets | file, line range and hash |
| Logs | full | a summary on the execution |
| Findings, decisions, assessments, verification results, history, audit | permanent | permanent |

After expiry a finding, comparison or decision still explains itself: the permanent record names the evidence that existed, its hash and the expiry date (#123, #144, #224, #253). The same policy applies to the CLI, imports, reports and the demo.

## Risk prioritization

The risk engine is a pure function, `evaluate(inputs, policy)`, in `argus_core`. It works in five steps:

1. **Technical severity** — CVSS from a source (NVD, CNA, ADP, advisory) or, when there is none (SAST, secrets, DAST), the normalized severity, flagged as “no CVSS”.
2. **Threat** — CISA KEV listing, EPSS bands and known exploitation.
3. **Context** — asset criticality, exposure, environment, impact, compensating controls, fix availability, detection confidence and service context.
4. **Precedence rules** — floors and ceilings (for example, KEV never lowers a priority, and missing EPSS never lowers a priority).
5. **Mapping** to P0 (Emergency) … P4 (Low).

Every input has **four states**: a known value (zero is a known value), `unknown` (no source has the data), `unavailable` (a source exists but could not be read, or its copy is past the freshness limit) and `not_applicable` (the factor does not apply, e.g. CVSS for a secret). **Absence never turns into low risk:** a factor without a known value contributes nothing that lowers the priority and is listed as a data gap. Rules of the default policy (#200):

- **Missing EPSS never lowers:** the priority computed with EPSS `unknown` or `unavailable` is never lower than the priority of the same inputs with the EPSS factor removed; a known EPSS lowers a priority only through an explicit policy rule. The engine uses the most recent EPSS record and shows its date. This compares two calculations of the same moment; it does not promise that a finding's priority never goes down over time — a new assessment can be lower when a known input changes (a fix becomes available, exposure drops).
- **Availability versus freshness:** a source that is down while its last copy is within the freshness limit still gives a known value from that copy, with its date; the input becomes `unavailable` only when no valid copy within the limit exists.
- **Several related CVEs:** for a finding whose source cites several CVEs, KEV, EPSS and CVSS come from the worst related CVE (listed in KEV first, then highest EPSS, then highest CVSS), and the explanation names it (#161).
- **CVSS-only priority** is `not_applicable` when no source gives a CVSS (SAST, secrets, most DAST); it is never derived from the normalized severity.
- **Floors and ceilings:** when a floor (e.g. KEV) and a ceiling (e.g. not exposed) conflict, the floor wins and the explanation records the conflict. Scores use fixed-point arithmetic with half-up rounding to one decimal before mapping; each band includes its lower bound.
- **Overrides** change the effective priority, never the computed assessment; both are shown.

| Factor | Source | Delivered by |
|---|---|---|
| Technical severity | CVSS by the metric policy, or the normalized severity when no CVSS exists | #187, #124 |
| KEV listing | CISA KEV catalog | #176 |
| EPSS | FIRST EPSS daily file and point lookups | #180 |
| Known exploitation | KEV and intelligence notes | #176, #185 |
| Asset criticality | asset field, set by the asset owner or an analyst with justification | #87, #88 |
| Exposure | asset field (external, internal, isolated) | #87, #88 |
| Environment | asset field (production, staging, development, lab) | #87, #88 |
| Impact | asset field (business impact, set by the asset owner) | #87, #88 |
| Compensating controls | finding context set by an analyst with justification | #214 |
| Fix availability | fixed version from the source | #136, #167 |
| Detection confidence | normalizer and correlation | #124, #145 |
| Service context | the service relation of the asset (port, protocol, exposed service) | #87, #162 |

Each assessment stores the priority, the CVSS-only priority, every factor with its contribution and a sentence, the data gaps, the policy version and the reference data used (KEV catalog version, EPSS date, CVSS source and date); it is never overwritten, and the current assessment of a finding is reachable directly, without scanning its history, through the risk module's own `current_assessment` record (never a column written into another module's table); an assessment computed from older inputs never replaces a newer current one (#201). Policies are YAML/JSON documents versioned in the database, validated by schema and simulated before activation. Overrides need a justification and are audited. Weights are judgment, not science — the interface says so.

## Technology stack

Versions were checked on 16 Dec 2026 on the official release pages; implementation pins them in lockfiles and by digest. Everything is free and compatible with AGPL-3.0. “current” means the latest stable release at implementation time: #8 replaces it with the version, date and source actually verified, and from then on the tables distinguish the **target** version, the **tested** version and the version shipped in the **distributed** artifact.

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

## Security model

**Assets to protect:** credentials and sessions · the organization's map of weaknesses (findings, assets, exposure) · snapshots of analyzed code · integration tokens · the audit trail · the integrity of priorities and exceptions.

**Trust boundaries:** 1. browser ↔ `web`/`api` · 2. CLI/CI ↔ `api` · 3. `api`/`worker` ↔ PostgreSQL/Redis · 4. `worker` ↔ `runner` · 5. `runner` ↔ scanner container · 6. scanner ↔ **analyzed code (assumed malicious)** · 7. server ↔ external intelligence sources and GitHub · 8. report uploads (untrusted) · 9. ZAP ↔ lab target · 10. webhook/SMTP egress.

| Threat | Example in ARGUS | Controls | Delivered by |
|---|---|---|---|
| **S**poofing | Session theft; leaked CI token | HttpOnly/SameSite cookie, rotation, CSRF; hashed, scoped, expiring tokens; MFA | #65, #70, #326 |
| **T**ampering | Silent priority change; repository with hooks/symlinks; forged report | Justified, audited overrides; `git archive` snapshot without hooks; hash and origin of every import; the server renormalizes CLI bundles | #113, #149, #172, #205 |
| **R**epudiation | “I never approved that risk” | Insert-only audit with actor, origin and diff | #77, #345 |
| **I**nformation disclosure | Detected secret displayed; IDOR on findings; report with source code | HMAC + mask; scope-based authorization; reports without secrets or code; redacted logs | #70, #78, #139, #265 |
| **D**enial of service | Zip bomb; huge scanner output; repository with millions of files | Upload, decompression, output, CPU, memory and time limits; bounded queue concurrency | #108, #114, #152 |
| **E**levation of privilege | Scanner container escape; self-promotion; Semgrep rule with code | Container without network, read-only, non-root, cap-drop, runner without database; tested RBAC matrix; rule packs are validated YAML only | #70, #103, #112 |

Abuse cases that become tests: repositories with a symlink to `/etc/passwd`, `.git/hooks/post-checkout`, a submodule pointing to the network, a `.gitattributes` filter, a 5 GB file or a `../` file name · a scanner that prints 2 GB, loops or tries to reach the network · Greenbone XML with an external entity or exponential expansion; CSV with `=HYPERLINK(...)` · webhooks or DAST targets pointing to `169.254.169.254`, `localhost`, internal networks, DNS rebinding or out-of-scope redirects · `<script>`/Markdown in finding messages · an Owner reading another owner's finding; a Viewer calling a write endpoint · tokens in GitHub clone logs; detected secrets in notifications · a tampered scanner image (digest and signature verified before use).

**Accepted residual risks:** the `runner` controls the container engine, so a compromised runner compromises the host — mitigated by a rootless engine, a runner without ports or secrets, and explicit documentation. Lookups to NVD/EPSS/OSV reveal which public CVEs/packages interest the instance; offline operation with a snapshot is supported. Each residual risk is accepted by an ADR: the runner and container engine by ADR-008 (#22), the lookups by ADR-015 (#29). In `docs/`, each security commitment also appears next to the domain it affects and points back to the threat model (#9).

## REST API

- Prefix `/api/v1`; JSON; the OpenAPI generated by FastAPI is **the contract** of both clients.
- Errors as **RFC 9457 Problem Details** (`application/problem+json`) with `type`, `title`, `status`, `detail`, `instance`, validation `errors[]` and `request_id`.
- Cursor pagination (`?limit=&cursor=`, max 200), sorting `?sort=-priority,first_seen`, documented query filters per resource. Every sort ends with `id` as a tie-breaker; the cursor carries the last sort key and id, and every page carries `as_of`. An item whose sort key changes between pages can move, so exports and bulk actions select by filter on the server instead of walking pages (#129, #132).
- `Idempotency-Key` on expensive creations (scans, imports, reports), kept 24 h and recorded with the created resource: the same key with a different body returns `422`, a concurrent repeat waits for the first result, and after expiry or a Redis restart a repeated key is checked against the stored resource before anything is created (#58). `ETag` + `If-Match` on triage and remediation edits.
- Long operations (scans, imports, reports, recalculation, gate evaluation) answer `202 Accepted` with a status resource; while a risk evaluation is pending, reads say so (`assessment.status = pending`) instead of showing an older priority as current. HTTP statuses describe the request; CLI exit codes are mapped by the CLI (a gate still pending after the wait time is exit code 7).
- `GET /api/v1/meta` returns the API version, the server version and the supported results-bundle formats; the CLI reads it before uploading (#51, #172).
- Authentication: session cookie + CSRF (web) or `Authorization: Bearer <token>` (CLI/CI); authorization on every route.
- ISO 8601 dates in UTC; missing data comes with an explicit state (`unknown`, `unavailable`, `not_applicable`), never zero.

| Resource | Main operations |
|---|---|
| `/auth` | login, logout, me, CSRF, MFA |
| `/users`, `/tokens` | users, roles, sessions; personal and service tokens |
| `/meta` | API and server versions, supported bundle formats (#51, #172) |
| `/organization`, `/business-units` | configuration, units and scales (administration is web-only in v1.0) |
| `/assets` | CRUD, identifiers, relations, observations, identity review, aggregated risk |
| `/projects`, `/repositories` | CRUD, revisions, analysis configuration, rule packs |
| `/scans`, `/scanners` | create, list, detail, streamed logs, cancel; scanner status |
| `/executions` | compare two executions, scan or import (#231); gate evaluation of an execution (#307) |
| `/bundles` | results bundle upload from the CLI (#172) |
| `/imports` | upload, format choice, preview, mapping templates, list, detail, per-record errors |
| `/findings` | list, detail, transitions, assignment, comments, bulk, history, correlations |
| `/dependencies`, `/secrets` | specialized SCA and secret views |
| `/vulnerabilities`, `/intelligence` | catalog and CVE detail (#186); KEV, EPSS, source status, manual sync, offline snapshot for the CLI (#195) |
| `/risk` | policies (versions, validation, simulation, activation), assessments, overrides, CVSS × contextual comparison |
| `/remediations`, `/verifications` | lifecycle, evidence, manual verification |
| `/sla` | policies, calendar, clocks, overdue |
| `/risk-acceptances`, `/false-positives` | requests, decisions, revocation, expiry (#242); scoped false-positive decisions (#247) |
| `/sboms` | generate, import, components, diff, export (#297, #298) |
| `/dast` | authorized targets, runs |
| `/automations` | schedules (edit on the web), runs, run now (#250, #254) |
| `/notifications` | inbox, preferences, rules, webhooks |
| `/reports`, `/analytics` | generate, history, download; indicators and series |
| `/integrations` | GitHub, GMP, SMTP, webhooks, connection test |
| `/audit` | query and export |
| `/health/*`, `/metrics` | health and metrics (outside `/api/v1`) |

### Web and CLI parity

| Capability | Web | CLI | Delivered by |
|---|---|---|---|
| Login, profile, tokens | ✔ | `argus login/logout/whoami`, `argus admin tokens` | #65, #70 |
| Users and audit | ✔ | `argus admin users`, `argus admin audit` | #70, #77 |
| Organization, units and scales | ✔ | not in v1.0: administration is web-only; `argus assets show` displays the scales | #82 |
| Assets and reconciliation | ✔ | `argus assets ...` | #86 |
| Projects, repositories and analysis configuration | ✔ | `argus projects ...` | #93, #100 |
| Server scans, logs, cancel | ✔ | `argus scans run/list/show/logs --follow/cancel` | #105 |
| Compare executions and commits | ✔ | `argus scans compare A B [--fail-on-new N]` | #229 |
| Local scan without a server + severity/KEV gate | — | `argus scan` | #170 |
| CI gate with the server policy | results on the web | `argus ci` | #305 |
| Import | ✔ (mapping wizard) | `argus imports upload --map file.yml` | #149, #165 |
| Findings, triage, bulk, correlations | ✔ | `argus findings list/show/triage/assign/comment/history/correlations` | #128, #144, #212 |
| Dependencies and secrets | ✔ | `argus findings list --type sca/secret` | #133, #139 |
| Risk: explain, policies, override | ✔ (editor + simulator) | `argus risk explain/policy/override` | #204 |
| Remediation, evidence, verification | ✔ | `argus remediations ...` | #217, #224 |
| SLA and exceptions | ✔ | `argus sla ...`, `argus exceptions ...` | #234, #240, #245 |
| Intelligence | ✔ | `argus intel status/sync/cve show/cache pull` | #192 |
| SBOM | ✔ | `argus sbom generate/import/diff/export` | #295 |
| DAST | ✔ | `argus dast targets/run` | #312, #316 |
| Reports | ✔ (including schedule editing) | `argus reports generate/list/download`, `argus reports schedule create/list/disable` | #265 |
| Dashboards and analytics | ✔ (charts) | `argus analytics summary/series` and the overview of `argus tui` | #260, #271 |
| Automations | ✔ (schedule editing) | `argus automations list/show/run` (read and run now) | #249 |
| Integrations, notifications | ✔ | not in v1.0: configuration is web-only; `argus status` shows their health | #255, #301 |

## CLI

**Installation and configuration (target):** from the local wheels built by #275 (`uv tool install dist/argus_cli-*.whl --find-links dist/`), or `uv tool install argus-cli`/`pipx install argus-cli` only once the package is published with the owner's authorization; command `argus`; container images for CI (#277). Profiles live in `~/.config/argus/config.toml` (`[profiles.default] server = "https://argus.local"`), selected with `--profile` or `ARGUS_PROFILE`. The token is stored in the system keyring, with a `0600` file fallback and a warning; `ARGUS_TOKEN` is used in CI and is never printed.

```text
argus
├── login | logout | whoami | status | version | completion                    #55 #69
├── scan [PATH] [--scanners semgrep,osv,gitleaks,trivy-fs,syft] [--engine container|native]
│       [--output table|json] [--format sarif|cyclonedx --out FILE] [--fail-on critical|high|medium|low|kev]
│       [--baseline FILE] [--upload --project NAME] [--enrich]               #171 #173 #195 #300
├── ci  [PATH] --project NAME [--fail-on P0..P4] [--baseline REF] [--wait SECONDS]
│       [--format sarif --out FILE]  (server policy; always uploads; needs a server)   #306
├── assets       list | show [--owners|--history] | create | update | identifiers | relations | review   #92
├── projects     list | show | create | update | repos add|list                     #99
│                config show|set | rules upload                                    #102
├── scans        run | list | show | logs [--follow] | cancel                       #111
│                compare A B [--fail-on-new N]                                     #233
├── imports      upload FILE [--input-format auto|trivy|openvas|sarif|cyclonedx|csv|json] [--map map.yml]
│                list | show | errors | continue ID --input-format FORMAT          #155 #168
├── findings     list | show                                                        #132
│                triage | assign | comment | history                               #216
│                correlations                                                      #148
├── risk         explain FINDING | policy show|validate|simulate|activate | override   #208
├── remediations list | show | create | assign | status | evidence add             #223
│                verify                                                            #227
├── sla          status | overdue                                                  #239
├── exceptions   request | approve | reject | revoke | list | history               #244
│                false-positive                                                    #247
├── intel        status | sync kev|epss|nvd|osv | cve show CVE-ID | cache pull       #195
├── sbom         generate PATH|IMAGE | import FILE | diff A B | export [--format cyclonedx] #300
├── dast         targets list|create | run TARGET                                  #320
├── reports      generate --type technical|executive --format html|json|csv|pdf
│                list | download | schedule create|list|disable                    #270 #323
├── analytics    summary | series                                                  #262
├── automations  list | show | run                                                 #254
├── admin        users | tokens | audit                                            #75 #81
└── tui                                                                            #272
```

The issue at the end of each line delivers that command. `--fail-on kev` and `--enrich` read a local KEV/EPSS cache filled by `argus intel cache pull` (#195); `--format cyclonedx` arrives with Syft (#300).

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

**Local mode:** `argus scan` analyzes the working tree as it is, uncommitted changes included; the result records the commit, `dirty: true` and the number of modified paths, and the server stores that coverage as *working tree*, never as the commit snapshot (#171). `ContainerExecutor` is the default; `NativeExecutor` (tools installed on the machine) is best effort and declared in the coverage.

**Results bundle (local mode → server):** `argus scan --upload` sends a `manifest.json` (bundle format version, CLI version, commit, dirty flag, tools, versions, configuration, hashes) plus the raw output of each scanner **without secret values**: Gitleaks runs with `--redact` and the bundle builder replaces any remaining secret by its mask before writing (#172); the value never leaves the machine, so the server cannot compute the instance HMAC for it (see minimization in [Data model](#data-model)). The server checks integrity (hashes), records the declared provenance as *client-reported*, revalidates and **renormalizes** with its own parsers; CLI normalization is only for local display. The server accepts the current bundle format and the previous one and rejects anything else with a Problem Details error naming the supported versions.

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
- Missing data shown as “unavailable” or “unknown” with a tooltip, never as zero.
- Destructive or sensitive actions require confirmation and a justification; no decorative button without a function.
- Code snippets with line numbers, line highlighting and masked secrets; scanner text always rendered as plain text.
- A “Why this priority?” panel on every finding.

**Language:** Brazilian Portuguese by default, English completed before v1.0 (react-i18next).

**Visual identity:** dark mode by default (light optional), Inter / IBM Plex Sans and JetBrains Mono, subtle motion, no “hacker” aesthetic. Contrast follows WCAG 2.2 AA (success criteria 1.4.3 and 1.4.11): normal text needs 4.5:1, large text and indicators 3:1. Each color therefore has a **fill** value (badges, buttons, charts) and a **text** value (links and colored text on `bg` or `surface`). Ratios were computed with the WCAG relative-luminance formula; #12 and #54 keep this table and add the light theme.

| Token | Fill | Text on `bg` / `surface` | Use | Contrast |
|---|---|---|---|---|
| `bg` | `#0B0F14` | — | background | — |
| `surface` | `#121821` | — | cards, tables | — |
| `text` | — | `#E5E7EB` | body text | 15.5 / 14.4 |
| `primary` | `#1E3A8A`, white label | — | navigation, primary actions | white on fill 10.4 |
| `accent` | `#0F766E`, white label | `#2DD4BF` | highlights, links, success | white on fill 5.5 · text 10.3 / 9.6 |
| `muted-accent` | `#6D5BD0`, white label | `#A78BFA` | intelligence, secondary charts | white on fill 5.2 · text 7.1 / 6.6 |
| `critical` | `#DC2626`, white label | `#F87171` | critical severity/priority only | white on fill 4.8 · text 7.0 / 6.4 |
| `high` | `#EA580C`, `#0B0F14` label | `#EA580C` | severity | dark on fill 5.4 · text 5.4 / 5.0 |
| `medium` | `#CA8A04`, `#0B0F14` label | `#CA8A04` | severity | dark on fill 6.5 · text 6.5 / 6.1 |
| `low` | `#2563EB`, white label | `#60A5FA` | severity | white on fill 5.2 · text 7.6 / 7.0 |
| `info` | `#64748B`, white label | `#94A3B8` | severity | white on fill 4.8 · text 7.5 / 7.0 |

The earlier single values failed as normal text (`accent` 3.51:1 on `bg` and 3.26:1 on `surface`; `critical` 3.98:1 on `bg`). Severity is never conveyed by color alone: a label or icon is always present. No screen exists yet, so conformance itself is verified later (#331).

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

**Performance protocol** (`RNF-PERF-01`..`03`, #13): every measurement records the machine (CPU, RAM, disk), the versions of ARGUS and its dependencies, the dataset, its distribution and how it was generated, the concurrency and whether caches were cold or warm. A latency measurement is five rounds after one warm-up, each with at least 200 requests; the p95 is computed per round by the nearest-rank method over all its requests, and the median and spread of the five round values are reported. Asynchronous work is measured to completion (from the `202` to the final state, queue time included), never by the `202` alone. Required rates follow from the targets — about 167 reassessments per second for #202 and about 417 records per second for #153 — and are not measurements. Capacity is measured per data class (rows and bytes per day, index sizes, queue lag during an import, restore time for a stated volume). A target is met when all five round values are within it, and only by a recorded measurement; none was measured during planning. #286 records the three targets (including the cold and warm runs of #283) and #338 repeats them on the release candidate.

**Definition of Done (every issue)**
- [ ] Acceptance criteria demonstrated and test results attached to the pull request.
- [ ] Documentation, decisions, limitations and relevant sources/licenses checked.
- [ ] Human review accepted and the complete delivery verified in `main`.
- [ ] The assignee records the integration reference (pull request and SHA in `main`) on the issue and closes it manually as completed.

**Acceptance issues** close differently: they wait until every implementation issue of the delivery is integrated, run the delivery-level scenarios on the integrated SHA and record on the issue that SHA plus an evidence index (one entry per criterion: command and result, pull request or capture). They do not open an empty pull request and do not repeat every test of earlier pull requests; when a versioned record is needed it goes to `docs/validation/` through a documentation pull request.

**First functional release — gate #286 (end of the “First functional release” milestone):** starts locally · authentication, RBAC and the audit trail · economical CI · assets, projects and local repositories · authorized local analysis with Semgrep, OSV-Scanner and Gitleaks · report import (Trivy, Greenbone, SARIF, CycloneDX, CSV/JSON, CLI bundle) · normalized findings persisted and linked to assets, with cross-source correlation · KEV, EPSS and CVSS integrated · priorities computed and explained, policies edited and overridden with comparison, aggregated risk per asset and project · triage, remediation with owners and states, SLA, exceptions, false positives, history · fix verification and scan comparison · automation and notifications · dashboards with real data · basic reports · connected and local CLI and the TUI · green automated tests · documentation indexed (#2, #14) · both [end-to-end flows](#end-to-end-flows) validated on web and CLI. **Every acceptance issue of milestones 1–6 blocks #286.**

**v1.0 — gate #338, publication #351:** everything above + Trivy and Syft run by ARGUS · SBOM with diff · GitHub and CI gate · GMP read access proven against a real Greenbone lab instance · ZAP baseline in the lab · PDF · MFA · ASVS review · AA accessibility · English translation · tested backup/restore · README with real screenshots · license and secret verification on the distributed artifacts · reproducible demonstration. #338 approves a **release candidate** (one SHA in `main`, frozen after the last pull request); publication — the tag on that SHA and the release with the artifacts verified by #341 — happens afterwards in #351, only with the owner's explicit authorization.

No integration is declared complete without a real test; anything missing is listed as pending.

## Architecture decisions

| ADR | Decision | Issue |
|---|---|---|
| ADR-001 | One ARGUS product joining the unified scanner and risk management, with web and CLI | #15 |
| ADR-002 | Modular monolith with RQ workers from the same codebase | #16 |
| ADR-003 | Monorepo with uv workspace and pnpm | #17 |
| ADR-004 | Web and CLI share one OpenAPI; the local CLI uploads raw outputs and the server renormalizes | #18 |
| ADR-005 | Domain model separating catalog, observation, finding, risk, remediation and exception | #19 |
| ADR-006 | PostgreSQL 18, SQLAlchemy 2.1 and Alembic with UUIDv7, UTC and JSONB for originals | #20 |
| ADR-007 | Redis 8 and RQ 3 with separate queues and rq cron | #21 |
| ADR-008 | Scanners in ephemeral containers through an isolated runner | #22 |
| ADR-009 | The analyzed repository is untrusted | #23 |
| ADR-010 | Scanner vulnerability databases downloaded by a dedicated job and mounted read-only | #24 |
| ADR-011 | Semgrep CE as the SAST engine with own rules; the Registry is never redistributed; Opengrep as an alternative | #25 |
| ADR-012 | Deterministic fingerprints per type and conservative correlation | #26 |
| ADR-013 | Normalized severity scale preserving the original, with no fictitious CVSS | #27 |
| ADR-014 | Deterministic, rule- and factor-based risk engine with a versioned policy and mandatory explanation | #28 |
| ADR-015 | Intelligence sources with local cache, per-value provenance and offline operation | #29 |
| ADR-016 | Linked finding and remediation states, and verification by equivalent coverage | #30 |
| ADR-017 | Server-side web sessions and scoped opaque tokens for CLI/CI, with Argon2id | #31 |
| ADR-018 | RBAC with four roles, fine-grained permissions and ownership scope | #32 |
| ADR-019 | Detected secrets are never persisted; integration credentials are encrypted | #33 |
| ADR-020 | Frontend with React 19, Vite, strict TypeScript, Tailwind 4, shadcn/ui and TanStack | #34 |
| ADR-021 | CLI with Typer, Rich and Textual; token in the keyring; stable outputs and exit codes | #35 |
| ADR-022 | Reports with autoescaped Jinja2, PDF with WeasyPrint and protected CSV | #36 |
| ADR-023 | DAST only as baseline/passive on authorized lab targets in an isolated network | #37 |
| ADR-024 | Demo mode through the same services, marked data and an intelligence snapshot with provenance | #38 |
| ADR-025 | Git flow on main only for now, one branch and pull request per issue, economical CI and the existing public repository | #39 |
| ADR-026 | Supply chain of ARGUS itself: locked versions, digests, signatures and dogfooding | #40 |
| ADR-027 | GitHub through a read-only fine-grained token; GitHub App as an evolution | #41 |
| ADR-028 | Observability with JSON logs, Prometheus metrics and health checks, without a mandatory external stack | #42 |
| ADR-029 | Notifications through a transactional outbox with in-app, signed webhook and optional SMTP | #43 |
| ADR-030 | Greenbone: import exported XML first and read over GMP, never starting scans | #44 |

## Glossary

| Term | Definition |
|---|---|
| Asset | Anything that can have findings: server, VM, workstation, application, database, container, image, service, network device, repository, component. The universal risk anchor. |
| Project | An application asset with AppSec context: repositories, analysis configuration, history per commit. |
| Vulnerability | A known catalog definition (CVE, GHSA, OSV ID), independent of any asset. |
| Observation | A normalized record from one scanner execution or import, with the original data preserved. |
| Finding | The occurrence of a problem on a specific asset/component/location; aggregates observations from several sources. |
| Evidence | Material that supports a finding or a fix. |
| Coverage | What an execution really analyzed: tool, version, rules/database, scope, status. |
| Risk assessment | Versioned engine output: P0–P4 priority, factors, explanation and data gaps. |
| Remediation | A fix task that can cover several findings and assets. |
| Verification | A before/after comparison with equivalent coverage. |
| Risk acceptance | A formal exception with justification, approver and expiry. |
| False positive | A finding reviewed as incorrect, with reason and evidence. |
| SLA | A configurable internal due date derived from a policy. |
| Observation time | When a source saw something (`observed_at`), distinct from when ARGUS received and processed it; recency and trends use it. |
| Identity review | The queue where an observation with an ambiguous asset waits for a human decision before it becomes part of a finding. |
| Acceptance gate | An acceptance issue that requires a list of other acceptances: #286 for the first functional release, #338 for v1.0. |
| Development priority | The `priority:*` label of an issue (order of work); not the risk priority of a finding. |
