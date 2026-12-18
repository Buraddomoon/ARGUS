# Non-functional requirements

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
