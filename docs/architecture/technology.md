# Technology stack

Planning baseline from the README at commit `e777804`. Exact targets for unresolved series and unpinned entries are `to verify`.

Versions were checked on 16 Dec 2026 on the official release pages; implementation pins them in lockfiles and by digest. Everything is free and compatible with AGPL-3.0. “current” means the latest stable release at implementation time; before use it is replaced by the exact version, date and source verified, and from then on the tables distinguish the **target** version, the **tested** version and the version shipped in the **distributed** artifact.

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
