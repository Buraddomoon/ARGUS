# Architecture overview

ARGUS is a **modular monolith** in Python with **workers** for heavy work, an **isolated runner** that executes scanners, and two clients (web and CLI) over the same OpenAPI contract. See the [architecture decisions](decisions/README.md) for the rationale and [issue #6](https://github.com/Buraddomoon/ARGUS/issues/6) for the documentation scope.

1. [Context](#context)
2. [Containers](#containers)
3. [Monorepo layout](#monorepo-layout)
4. [Server modules](#server-modules)
5. [Contracts](#contracts)
6. [Data pipeline](#data-pipeline)
7. [Scan execution](#scan-execution)
8. [State machines](#state-machines)
9. [Networks and trust](#networks-and-trust)
10. [Observability](#observability)

## Context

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

## Containers

```mermaid
flowchart TB
  subgraph edge[edge network]
    WEB[web: Caddy serving the React SPA + /api proxy]
  end
  subgraph backend[backend network]
    WEB_BACKEND[web backend interface]
    API[api: FastAPI]
    WRK[worker: RQ — scans, imports, intel, risk, notify, reports, default]
    CRON[cron: rq cron]
    PG[(PostgreSQL)]
    RD[(Redis backend interface)]
  end
  subgraph sandbox[sandbox network]
    RUN[runner: RQ sandbox queue — no database access]
    RD_SANDBOX[(Redis sandbox interface)]
  end
  ENG[[rootless container engine]]
  SC1[[ephemeral scanner --network none]]
  CLI[argus CLI] -->|HTTPS + token| WEB
  WEB -.-|same web service| WEB_BACKEND
  WEB_BACKEND -->|/api proxy| API
  API --> PG & RD
  WRK --> PG & RD
  CRON --> RD
  RUN -->|Redis only| RD_SANDBOX
  RD -.-|same Redis service| RD_SANDBOX
  RUN --> ENG --> SC1
  VOLW[(workspaces volume)] --- WRK & RUN & SC1
  VOLD[(read-only scanner-db volume)] --- SC1
```

- `api`, `worker`, `cron` and `runner` are **the same Python package** (`argus_server`) with different entrypoints.
- Network membership: `web` joins `edge` and `backend` (it proxies `/api` to `api`); `redis` joins `backend` and `sandbox`; `runner` joins only `sandbox` and reaches nothing but Redis. The `worker` consumes the `scans` queue (preparation, parsing, normalization, correlation) and enqueues one job per tool on `sandbox`.
- The `runner` only receives the job specification and paths in the workspace volume; it has no database credential and no application secret.
- Compose profiles: `core` (web, api, worker, cron, postgres, redis), `scan` (runner + scanner images), `dast` (ZAP + lab web app on an internal network without egress), `dev` (Mailpit, webhook receiver).

## Monorepo layout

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

## Server modules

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
| automation | schedules, runs, routine catalog |
| notifications | rules, notifications, deliveries |
| reports / analytics | reports, snapshots, indicators |
| sbom | SBOMs, components, diffs |
| dast | authorized targets, runs |
| integrations | GitHub, GMP, SMTP, webhooks, encrypted credentials |

### Scheduled routines

Each server module declares its routines in code through `RoutineCatalog`, including the name, default schedule, timeout and retry policy ([#252](https://github.com/Buraddomoon/ARGUS/issues/252)). The `cron` service runs `rq cron`, which reads the automation module's `Schedule` table as its source of scheduled jobs. `AutomationRun` records the run history. [ADR-007](decisions/README.md#adr-007) and [#251](https://github.com/Buraddomoon/ARGUS/issues/251) describe the migration of the initial static KEV entry to `Schedule`.

### Read projections

Each read projection lives in its owning module's repository. That module's outbox consumer refreshes it and the same module provides the rebuild command. The owner documents the accepted lag and exposes freshness to the reader ([ADR-002](decisions/README.md#adr-002)).

| Read projection | Location and rebuild owner | Accepted lag |
|---|---|---|
| Finding list, if batched service reads need a projection at scale ([#129](https://github.com/Buraddomoon/ARGUS/issues/129)) | The `findings` module stores it, refreshes it from outbox events and provides the rebuild command. | Eventual refresh with a documented lag budget. The finding list shows the refresh timestamp and lag. The performance test measures latency at the API response. |

## Contracts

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

## Data pipeline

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

## Scan execution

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
  W->>W: workspace cleanup, minimized raw output kept as an artifact with retention
```

The request that creates a scan writes the scan and an outbox event in one transaction; if a process stops between the database write and the enqueue, the dispatcher enqueues it again, and every job is idempotent by scan and stage.

## State machines

Execution covers scans, imports and queue job attempts. The business lifecycle tracks findings, remediations and verification outcomes. An execution provides evidence for the business lifecycle, whose transitions follow [ADR-016](decisions/README.md#adr-016) and the precedence rules below.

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

### Import and job-attempt execution

```mermaid
flowchart TB
  subgraph Import[Import execution]
    UP[Accepted upload] --> BATCH[Process batches and record per-record errors]
    BATCH --> RESULT[Record import result and counts]
  end
  subgraph Attempt[RQ job attempt]
    QUEUED[Queued job] --> STARTED[Started attempt]
    STARTED --> FINISHED[Record result or failure]
    STARTED -->|left in the started registry after restart| QUEUED
  end
```

The import model defines the persisted `ImportJob` states ([#150](https://github.com/Buraddomoon/ARGUS/issues/150)). Batch processing resumes from committed checkpoints ([#153](https://github.com/Buraddomoon/ARGUS/issues/153)). RQ requeues jobs left in the started registry after a restart, and jobs resume from their last committed stage ([ADR-007](decisions/README.md#adr-007)).

### Finding and remediation states

```mermaid
flowchart TB
  REM[Remediation: MITIGATION_APPLIED or PENDING_VERIFICATION]
  PENDING[Finding: FIXED_PENDING_VERIFICATION]
  RESULT[Verification outcome: first matching rule]
  FIXED[Finding: VERIFIED_FIXED]
  REOPENED[Finding: REOPENED]
  REM -->|least advanced linked open remediation| PENDING
  PENDING -->|reassess with execution evidence| RESULT
  RESULT -->|VERIFIED_FIXED with equivalent coverage| FIXED
  FIXED -->|later observation of the finding| REOPENED
```

The figure highlights the verification and regression path. The workflow states and precedence rules below govern the full lifecycle.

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

## Networks and trust

- `edge`: `web`. `backend`: `web` (proxy only), api, worker, cron, postgres, redis. `sandbox`: runner and redis. Scanner containers: `--network none`. DAST: an internal `dast-lab` network with ZAP and the lab web app, without a route outside.
- Scanner vulnerability databases (OSV offline, Trivy DB) are downloaded by a dedicated networked job and mounted read-only into the scanners.
- Server egress goes only through the shared egress guard: allowlist, DNS resolved once and validated, private and metadata ranges blocked, redirects kept in scope. Allowed destinations: the intelligence sources (KEV, EPSS, NVD, CVE Program, OSV, CWE), GitHub, registered webhooks, the configured SMTP server, the configured Greenbone GMP host, scanner database downloads (`scanner-db-sync` jobs), the optional Semgrep Registry sync and the container registry for pinned scanner images. Nothing else, and never from inside a scanner container.

## Observability

JSON logs (structlog) with `request_id`, `job_id`, `scan_id`; Prometheus metrics at `/metrics` (queues, latency, enrichment failures, last synchronizations); `/health/live` and `/health/ready`; a health page on the web and `argus status` in the CLI. Prometheus and Grafana are optional. Readiness depends only on the **essential** components (api, PostgreSQL, Redis, worker heartbeat); **optional** components (runner and scanners, DAST lab, SMTP, Greenbone, each intelligence source) report `ok`, `degraded`, `disabled` or `unavailable` without failing readiness, so turning an optional profile off never marks the product as down.
