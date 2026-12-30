# Test strategy and release acceptance

## Test pyramid

| Layer | Tools | Content |
|---|---|---|
| Unit (`packages/core`) | pytest, hypothesis | normalization, fingerprints, correlation, risk engine (scenario table + properties), SLA, verification |
| Parser contract | pytest + `fixtures/` | **real** outputs of each scanner/report with the tool version recorded, plus malformed and huge files |
| Server integration | pytest + compose Postgres/Redis | API, RBAC matrix (role × route), migrations, jobs, outbox |
| Sandbox | pytest marked `slow` | real scanners on the lab projects, including escape and limit cases |
| Web | Vitest, Testing Library, MSW | components, forms, tables, filters, empty/error states |
| CLI | Typer CliRunner + integration | outputs, exit codes, profiles, upload |
| E2E | Playwright | complete demonstration flow on the web |
| Security | dedicated tests | abusive uploads, SSRF, path traversal, stored XSS, IDOR, CSV injection, absent secrets |

Suites that share PostgreSQL or Redis run one at a time.

## Economical CI

[ADR-025](../architecture/decisions/README.md#adr-025) records the CI decision. [`RF-GH-03`](../product/requirements.md) specifies the workflow requirements.

Fast CI runs on pull requests to `main` and pushes to `main`. It uses the pull request diff or the commits included in the push to select jobs. A newer run for the same event and ref cancels the older run.

The `changes` job evaluates each filter in [the workflow](../../.github/workflows/ci.yml). A path matches a filter when it matches any included pattern and no excluded pattern. When several filters match, their jobs all run. For example, changing `scripts/docs_check.py` selects Python and Documentation links, and changing the workflow selects all checks.

| Filter | Included paths | Excluded paths | Jobs selected |
|---|---|---|---|
| `python` | `apps/server/**`, `packages/**`, `scripts/**`, `tests/**`, `alembic.ini`, `infra/**`, `.env.example` | `**/*.md` | Python server and shared packages |
| `cli` | `apps/cli/**` | `**/*.md` | CLI |
| `web` | `apps/web/**`, `package.json`, `pnpm-lock.yaml`, `pnpm-workspace.yaml`, `eslint.config.mjs` | `**/*.md` | Web |
| `shared` | `apps/server/argus_server/**/*.py`, `scripts/export_openapi.py`, `scripts/ci_coverage.py`, `**/openapi.{json,yaml,yml}`, `contracts/**`, `schemas/**`, `packages/core/**`, `packages/scanners/**`, `fixtures/**`, `pyproject.toml`, `uv.lock`, `.python-version`, `Makefile`, `.github/workflows/ci.yml` | `docs/**`, `**/*.md` | Python server and shared packages, CLI, Web and OpenAPI client drift |
| `openapi` | `apps/server/pyproject.toml`, `apps/cli/argus_cli/api_models.py`, `apps/cli/pyproject.toml`, `apps/web/src/api/schema.d.ts`, `apps/web/package.json`, `package.json`, `pnpm-lock.yaml`, `pnpm-workspace.yaml`, `scripts/__init__.py`, `scripts/generate_clients.py`, `tests/test_client_generation.py` | — | OpenAPI client drift |
| `docs` | `docs/**`, `**/*.md`, `scripts/docs_check.py`, `.github/workflows/ci.yml` | — | Documentation links |

The Python jobs run strict mypy, Ruff and fast pytest. The server job also checks module boundaries. Line coverage is reported per Python package with branch measurement enabled. The server requires 80% and the shared core requires 90% once it has executable code. Empty packages report `no tests yet`. Web runs ESLint, Prettier, strict TypeScript and Vitest.

OpenAPI client drift compares the committed CLI models and web types with a fresh generation from the same FastAPI export. Run `make generate` and commit the updated artifacts after changing the contract.

For release evidence, manually dispatch all fast checks from `main` and pass the full candidate SHA. Each check uses that exact checkout. Record the candidate SHA and the GitHub Actions run URL together.

```bash
gh workflow run ci.yml --ref main -f sha="$CANDIDATE_SHA"
```

The heavy workflows run on their weekly schedules on `main` or by manual dispatch. The estimates include runner setup and downloads.

| Workflow | Weekly schedule (UTC) | Estimated Linux runner minutes | Checks today | Manual dispatch |
|---|---|---:|---|---|
| [Integration](../../.github/workflows/integration.yml) | Monday 03:17 | 5–12 | `make smoke` checks the disposable core stack through the CLI and Chromium. Then `pytest -m integration` runs with disposable PostgreSQL, Redis, and the Compose API checks enabled. | `gh workflow run integration.yml --ref main` |
| [Scanners](../../.github/workflows/scanners.yml) | Tuesday 03:37 | 1–2 | Builds a placeholder image, checks its source revision label, and verifies its output with networking disabled. | `gh workflow run scanners.yml --ref main` |
| [End-to-end](../../.github/workflows/e2e.yml) | Wednesday 03:47 | 2–5 | Playwright launches Chromium and verifies a state change on a placeholder page. | `gh workflow run e2e.yml --ref main` |

Record each run's commit SHA, URL, and job duration for validation evidence.

## End-to-end evidence

The journeys and their step IDs are in the [product scope guide](../product/scope.md#end-to-end-flows). Capture the initiating action in each interface named under **Starts in** and the result in each interface named under **Visible in**. Where the row allows either web or CLI, cover both supported entry points across the runs. Record the commit under test and common entity or run IDs so the web and CLI observations can be matched. Mark demo data as demonstration data and record the date of the public intelligence snapshot.

### Risk management

| Step ID | Web evidence | CLI evidence | Evidence outside ARGUS |
|---|---|---|---|
| `RM-01` | Successful sign-in and authenticated view for the bootstrapped administrator. | Bootstrap transcript, successful CLI sign-in and an authenticated response for the same administrator. | — |
| `RM-02` | Saved organization, business unit and scales. Capture asset creation and the stored criticality and exposure. | Capture asset creation and read back the same inventory, including its organization and business-unit context and asset ratings. | — |
| `RM-03` | Greenbone/OpenVAS XML upload and the resulting import ID and status. | Upload command and output with the import ID and status. | — |
| `RM-04` | Trivy JSON upload and the resulting import ID and status. | Upload command and output with the import ID and status. | — |
| `RM-05` | Import detail with the total, accepted, rejected and pending-identity counts and per-record errors. Reconcile the counts and errors with the source file. | Import detail output with matching counts and per-record errors for the same import. | — |
| `RM-06` | Identity review queue entry before and after the decision, with the resulting asset link on the finding. | Pending entry, resolution command and resulting asset link in the finding output. | — |
| `RM-07` | Finding detail showing normalized and preserved original fields, plus the proposed cross-source match in the review queue. | Finding and correlation outputs showing the same original and normalized values and proposed match. | — |
| `RM-08` | Finding enrichment with KEV, EPSS and CVSS values and a freshness date per source. | Enrichment and source-status output for the same finding, with the corresponding source dates. | — |
| `RM-09` | “Why this priority?” view showing the assigned priority, contributing factors and data gaps. | Risk explanation output with the same priority, factors and data gaps. | — |
| `RM-10` | Comparison view showing the CVSS-only and contextual priorities and the reason for the difference. | Comparison output with the same two priorities and reason. | — |
| `RM-11` | Creation and detail views showing one remediation ID, its linked findings and the assigned owner. | Creation command and readback with the remediation ID, finding IDs and owner. | — |
| `RM-12` | SLA view showing the applied policy and the due date it computed. | SLA output showing the policy and due date for the same record. | — |
| `RM-13` | Decision and history views for the selected finding, with approver and expiry for a risk acceptance or evidence and scope for a false positive. | Decision command and readback with the same decision and its approval and expiry or evidence and scope. | — |
| `RM-14` | Recorded fix in the remediation history and the resulting pending-verification state. | Fix-recording command and remediation output showing pending verification. | Record the fix applied externally and its reference used in ARGUS. |
| `RM-15` | New report import and verification detail showing `VERIFIED_FIXED` with equivalent coverage, `INCONCLUSIVE` with partial coverage and `COVERAGE_CHANGED` with a changed tool or scope. | Import and verification outputs showing the same findings, coverage and outcomes. | — |
| `RM-16` | Technical and executive report generation and charts distinguishing real reduction from coverage loss. | Report generation output, both report files and `argus analytics` output showing the same distinction. | — |

### AppSec

| Step ID | Web evidence | CLI evidence | Evidence outside ARGUS |
|---|---|---|---|
| `AS-01` | Project creation and repository association, showing the project ID and authorized local lab repository. | Registration and association commands and output with the matching IDs. | — |
| `AS-02` | Saved analysis settings showing the three scanners and their limits. | Configuration command and readback showing the same scanners and limits. | — |
| `AS-03` | Scan submission and execution history showing the commit, run ID, states and logs. | Submission output and the same run's status and log output. | — |
| `AS-04` | Finding views for SAST, dependencies and secrets, with the secret rendered as a masked preview. | Finding output for all three types, with the secret rendered as a masked preview. | — |
| `AS-05` | Triage actions and history showing the confirmed finding and the scoped false positive with its evidence. | Triage commands and readback showing both decisions, including the false-positive scope and evidence. | — |
| `AS-06` | Upgrade suggestion showing the cited source and the fixed version it reports. | Finding or remediation output showing the same fixed version and source reference. | — |
| `AS-07` | — | — | Lab fix script result and resulting Git commit SHA. |
| `AS-08` | Submission for the new commit and verification detail showing `VERIFIED_FIXED` for the fixed findings and open states for the others. | Scan and verification output for the same commit and findings. | — |
| `AS-09` | Comparison view for both commits showing new, resolved, persistent and inconclusive results. | Comparison command and output with the same commit pair and classifications. | — |
| `AS-10` | Import and findings views showing the server-renormalized results in the same project. | Local `argus scan` output and severity-gate exit status, followed by the bundle-upload result and its server import ID. | — |

Pair the masked-secret captures with the persistence canary test result required by [`RNF-SEC-12`](../product/non-functional-requirements.md).

## Performance protocol

Use the targets and workloads in the [non-functional requirements](../product/non-functional-requirements.md) for `RNF-PERF-01` through `RNF-PERF-03`.

1. Record the machine (CPU, RAM and disk), ARGUS and dependency versions, dataset, data distribution, generation method, concurrency and cache state (cold or warm).
2. For latency, run one warm-up, then five measured rounds of at least 200 requests each. Sort the `N` request latencies in each round and take the value at rank `ceil(0.95 × N)` (one-based) as that round's p95. Report all five round values, their median and their spread.
3. Measure asynchronous work from the `202` response through the final state, including queue time. For the import target, time from the end of upload through the final import record and record peak worker memory. Record the scan's cold and warm results separately.
4. Measure capacity per data class. Record rows and bytes per day, index sizes, queue lag during an import and restore time for a stated volume.

The targets imply about 167 risk reassessments per second (100k findings within 10 minutes on the reference machine while the finding list stays within `RNF-PERF-01`) and about 417 imported records per second (`RNF-PERF-02`, 50k records in under 2 minutes). These figures are derived from the targets. Performance measurements are pending.

A target passes when a recorded measurement shows that all five round values are within it. The first functional release records the three targets, including cold and warm scans. v1.0 repeats the measurements on the release candidate.

## Release acceptance criteria

Demonstrate integration with real tests and list missing evidence as pending. Follow the [Definition of Done](../../CONTRIBUTING.md#definition-of-done) and the [acceptance issue workflow](../../CONTRIBUTING.md#issues-that-close-without-a-pull-request) for the integrated SHA and evidence index.

### First functional release

- Starts locally.
- Authentication, RBAC and the audit trail.
- [Economical CI](#economical-ci).
- Assets, projects and local repositories.
- Authorized local analysis with Semgrep, OSV-Scanner and Gitleaks.
- Report import for Trivy, Greenbone, SARIF, CycloneDX, CSV/JSON and CLI bundles.
- Normalized findings persisted and linked to assets, with cross-source correlation.
- KEV, EPSS and CVSS integrated.
- Priorities computed and explained, policies edited and overridden with comparison, and aggregated risk per asset and project.
- Triage, remediation with owners and states, SLA, exceptions, false positives and history.
- Fix verification and scan comparison.
- Automation and notifications.
- Dashboards with real data.
- Basic reports.
- Connected and local CLI and the TUI.
- Green automated tests.
- Documentation indexed.
- Both [end-to-end flows](#end-to-end-evidence) validated on web and CLI.

### v1.0

Meet all first functional release criteria and demonstrate the following.

- Trivy and Syft run by ARGUS.
- SBOM with diff.
- GitHub and CI gate.
- GMP read access proven against a real Greenbone lab instance.
- ZAP baseline in the lab.
- PDF.
- MFA.
- ASVS review.
- AA accessibility.
- English translation.
- Tested backup and restore.
- README with real screenshots.
- License and secret verification on the distributed artifacts.
- Reproducible demonstration.

Approve the release candidate on one frozen commit of `main`. Publish the tag and release from that same commit with the artifacts verified on it.
