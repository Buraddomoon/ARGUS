# Technology stack

The choices below come from the [approved README at `e777804`](https://github.com/Buraddomoon/ARGUS/blob/e777804/README.md#technology-stack).
The verification pass on 21 December 2026 checked which stable releases were available by 16 December 2026 UTC.
The target column records the approved exact release or the latest stable release available within the approved series on that date.
For tools without an approved series, it records the stable release available on that date as a planning reference.
Delivery issues verify the exact version again and pin packages in lockfiles and images by digest.

Fill the tested column when a delivery records test evidence for its pin. Fill the distributed column from the actual artifact inventory.
[RNF-LIC-01](../product/non-functional-requirements.md#non-functional-requirements) requires AGPL-3.0-compatible dependencies and prohibits redistribution of Semgrep Registry rules.
The tables record upstream licensing for the named releases. The final inventory records what ARGUS actually redistributes, its origin and the license review evidence.

## Backend and workers

| Technology | Target version | Tested version | Distributed version | Upstream license | Verified (UTC) | Source | Reason or constraint |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Python | 3.14.11 | 3.14.11 | not distributed yet | [PSF](https://docs.python.org/3.14/license.html) | 2026-12-21 | [Upstream](https://www.python.org/downloads/release/python-31411/) | Mature ecosystem on Python 3.14. |
| Python (scheduled CI) | 3.15.3 |  | not distributed yet | [PSF](https://docs.python.org/3.15/license.html) | 2026-12-21 | [Upstream](https://www.python.org/downloads/release/python-3153/) | Exercise Python 3.15 in a scheduled job. |
| FastAPI | 0.168.1 | 0.168.1 | not distributed yet | MIT | 2026-12-21 | [Upstream](https://pypi.org/project/fastapi/0.168.1/) | Native OpenAPI, Pydantic and async. |
| Uvicorn | 0.58.0 | 0.58.0 | not distributed yet | BSD-3-Clause | 2026-12-29 | [Upstream](https://pypi.org/project/uvicorn/0.58.0/) | ASGI server for the API. |
| Pydantic | 2.14.4 | 2.14.4 | not distributed yet | MIT | 2026-12-21 | [Upstream](https://pypi.org/project/pydantic/2.14.4/) | Strict validation. |
| pydantic-settings | 2.14.2 | 2.14.2 | not distributed yet | MIT | 2026-12-21 | [Upstream](https://pypi.org/project/pydantic-settings/2.14.2/) | Environment settings. |
| SQLAlchemy | 2.1.10 | 2.1.10 | not distributed yet | MIT | 2026-12-21 | [Upstream](https://pypi.org/project/sqlalchemy/2.1.10/) | Typed ORM and parameterized queries. |
| Alembic | 1.20.1 | 1.20.1 | not distributed yet | MIT | 2026-12-21 | [Upstream](https://pypi.org/project/alembic/1.20.1/) | Versioned migrations. |
| psycopg | 3.3.10 | 3.3.10 | not distributed yet | LGPL-3.0-only | 2026-12-21 | [Upstream](https://pypi.org/project/psycopg/3.3.10/) | Modern PostgreSQL driver. |
| PostgreSQL | 18.7 | 18.7 | not distributed yet | [PostgreSQL](https://www.postgresql.org/about/licence/) | 2026-12-21 | [Upstream](https://www.postgresql.org/docs/release/18.7/) | JSONB, partial indexes and maturity. Re-evaluate PostgreSQL 19 before v1.0. |
| Redis | 8.12.2 | 8.12.2 | not distributed yet | [AGPL-3.0, RSALv2 or SSPLv1](https://github.com/redis/redis/blob/8.12.2/LICENSE.txt) | 2026-12-21 | [Upstream](https://github.com/redis/redis/releases/tag/8.12.2) | Queues, sessions and cache. |
| redis (Python client) | 8.2.1 | 8.2.1 | not distributed yet | MIT | 2026-12-29 | [Upstream](https://pypi.org/project/redis/8.2.1/) | Redis connection and worker heartbeat checks. |
| Valkey (alternative) | 9.2.2 |  | not distributed yet | BSD-3-Clause | 2026-12-21 | [Upstream](https://github.com/valkey-io/valkey/releases/tag/9.2.2) | Compatible alternative for queues, sessions and cache. |
| RQ | 3.1.0 | 3.1.0 | not distributed yet | BSD-2-Clause | 2026-12-21 | [Upstream](https://pypi.org/project/rq/3.1.0/) | Queues, timeouts, retries, scheduling with native `rq cron` and concurrency control with `RateLimit`. |
| structlog | 26.1.0 | 26.1.0 | not distributed yet | MIT OR Apache-2.0 | 2026-12-21 | [Upstream](https://pypi.org/project/structlog/26.1.0/) | JSON logs. |
| prometheus-client | 0.27.0 | 0.27.0 | not distributed yet | Apache-2.0 AND BSD-2-Clause | 2026-12-21 | [Upstream](https://pypi.org/project/prometheus-client/0.27.0/) | Metrics. |
| argon2-cffi | 25.1.0 |  | not distributed yet | MIT | 2026-12-21 | [Upstream](https://pypi.org/project/argon2-cffi/25.1.0/) | Argon2id. |
| cryptography | 51.0.1 |  | not distributed yet | Apache-2.0 OR BSD-3-Clause | 2026-12-21 | [Upstream](https://pypi.org/project/cryptography/51.0.1/) | AES-GCM. |
| defusedxml | 0.7.1 |  | not distributed yet | PSF | 2026-12-21 | [Upstream](https://pypi.org/project/defusedxml/0.7.1/) | Safe XML parsing for Greenbone. |
| httpx | 0.29.0 | 0.29.0 | not distributed yet | BSD-3-Clause | 2026-12-21 | [Upstream](https://pypi.org/project/httpx/0.29.0/) | HTTP with timeouts. |
| httpx2 | 2.18.4 | 2.18.4 | not distributed yet | BSD-3-Clause AND MIT | 2026-12-29 | [Upstream](https://pypi.org/project/httpx2/2.18.4/) | Test-only transport for the FastAPI test client. |
| Jinja2 | 3.1.6 |  | not distributed yet | [BSD-3-Clause](https://github.com/pallets/jinja/blob/3.1.6/LICENSE.txt) | 2026-12-21 | [Upstream](https://pypi.org/project/jinja2/3.1.6/) | HTML reports. |
| WeasyPrint | 70.0 |  | not distributed yet | [BSD-3-Clause](https://github.com/Kozea/WeasyPrint/blob/v70.0/LICENSE) | 2026-12-21 | [Upstream](https://pypi.org/project/weasyprint/70.0/) | PDF reports. |
| python-gvm | 27.11.0 |  | not distributed yet | GPL-3.0-or-later | 2026-12-21 | [Upstream](https://pypi.org/project/python-gvm/27.11.0/) | Greenbone GMP read access. |
| uv | 0.13.17 | 0.13.17 | not distributed yet | MIT OR Apache-2.0 | 2026-12-21 | [Upstream](https://pypi.org/project/uv/0.13.17/) | Workspace. |
| ruff | 0.17.7 | 0.17.7 | not distributed yet | MIT | 2026-12-21 | [Upstream](https://pypi.org/project/ruff/0.17.7/) | Linting and formatting. |
| mypy | 2.4.1 | 2.4.1 | not distributed yet | MIT | 2026-12-21 | [Upstream](https://pypi.org/project/mypy/2.4.1/) | Type checking. |
| pytest | 9.2.0 | 9.2.0 | not distributed yet | MIT | 2026-12-21 | [Upstream](https://pypi.org/project/pytest/9.2.0/) | Tests. |
| Coverage.py | 7.18.1 | 7.18.1 | not distributed yet | Apache-2.0 | 2026-12-30 | [Upstream](https://pypi.org/project/coverage/7.18.1/) | Measures branch coverage and supplies per-package line coverage for the fast CI gates. |
| import-linter | 2.18 | 2.18 | not distributed yet | BSD-2-Clause | 2026-12-28 | [Upstream](https://pypi.org/project/import-linter/2.18/) | Server module import boundaries. |
| Hypothesis | 6.177.0 |  | not distributed yet | MPL-2.0 | 2026-12-21 | [Upstream](https://pypi.org/project/hypothesis/6.177.0/) | Property-based tests. |
| RESPX | 0.23.1 |  | not distributed yet | BSD-3-Clause | 2026-12-21 | [Upstream](https://pypi.org/project/respx/0.23.1/) | HTTP mocking. |

## CLI

| Technology | Target version | Tested version | Distributed version | Upstream license | Verified (UTC) | Source | Reason or constraint |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Typer | 0.29.4 | 0.29.4 | not distributed yet | MIT | 2026-12-21 | [Upstream](https://pypi.org/project/typer/0.29.4/) | Typed commands and completions. |
| Rich | 15.0.0 | 15.0.0 | not distributed yet | MIT | 2026-12-21 | [Upstream](https://pypi.org/project/rich/15.0.0/) | Tables and progress. |
| Textual | 8.2.8 |  | not distributed yet | MIT | 2026-12-21 | [Upstream](https://pypi.org/project/textual/8.2.8/) | Terminal dashboard (`argus tui`). |
| keyring | 25.7.0 |  | not distributed yet | MIT | 2026-12-21 | [Upstream](https://pypi.org/project/keyring/25.7.0/) | Token storage in the system keyring. |
| datamodel-code-generator | 0.113.0 | 0.113.0 | not distributed yet | MIT | 2026-12-30 | [Upstream](https://pypi.org/project/datamodel-code-generator/0.113.0/) | Client models from OpenAPI. |

## Frontend

| Technology | Target version | Tested version | Distributed version | Upstream license | Verified (UTC) | Source | Reason or constraint |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Node.js | 26.15.0 LTS | 26.15.0 | not distributed yet | [MIT](https://github.com/nodejs/node/blob/v26.15.0/LICENSE) (core) | 2026-12-21 | [Upstream](https://nodejs.org/en/blog/release/v26.15.0) | Build. |
| pnpm | 12.30.0 | 12.30.0 | not distributed yet | MIT | 2026-12-21 | [Upstream](https://registry.npmjs.org/pnpm/12.30.0) | JavaScript workspace. |
| TypeScript | 7.0.2 | 7.0.2 | not distributed yet | Apache-2.0 | 2026-12-21 | [Upstream](https://registry.npmjs.org/typescript/7.0.2) | Types in strict mode. |
| Node.js type definitions | 26.6.12 | 26.6.12 | not distributed yet | MIT | 2026-12-29 | [Upstream](https://registry.npmjs.org/@types/node/26.6.12) | Types for build and test configuration. |
| React | 19.3.1 | 19.3.1 | not distributed yet | MIT | 2026-12-29 | [Upstream](https://registry.npmjs.org/react/19.3.1) | User interface. |
| React DOM type definitions | 19.3.0 | 19.3.0 | not distributed yet | MIT | 2026-12-29 | [Upstream](https://registry.npmjs.org/@types/react-dom/19.3.0) | Strict browser rendering types. |
| React type definitions | 19.3.4 | 19.3.4 | not distributed yet | MIT | 2026-12-29 | [Upstream](https://registry.npmjs.org/@types/react/19.3.4) | Strict UI types. |
| React DOM | 19.3.1 | 19.3.1 | not distributed yet | MIT | 2026-12-29 | [Upstream](https://registry.npmjs.org/react-dom/19.3.1) | Browser rendering. |
| Vite | 8.4.4 | 8.4.4 | not distributed yet | MIT | 2026-12-29 | [Upstream](https://registry.npmjs.org/vite/8.4.4) | Build and development server. |
| Vite React plugin | 6.4.0 | 6.4.0 | not distributed yet | MIT | 2026-12-29 | [Upstream](https://registry.npmjs.org/@vitejs/plugin-react/6.4.0) | React compilation and development refresh. |
| Tailwind CSS | 4.3.5 | 4.3.5 | not distributed yet | MIT | 2026-12-29 | [Upstream](https://registry.npmjs.org/tailwindcss/4.3.5) | Styling with design tokens. |
| Tailwind CSS Vite plugin | 4.3.5 | 4.3.5 | not distributed yet | MIT | 2026-12-29 | [Upstream](https://registry.npmjs.org/@tailwindcss/vite/4.3.5) | Compiles Tailwind styles for Vite. |
| tailwind-merge | 3.7.3 | 3.7.3 | not distributed yet | MIT | 2026-12-29 | [Upstream](https://registry.npmjs.org/tailwind-merge/3.7.3) | Merges Tailwind component classes. |
| shadcn/ui CLI | 4.24.1 |  | not distributed yet | MIT | 2026-12-21 | [Upstream](https://registry.npmjs.org/shadcn/4.24.1) | Accessible components maintained in the project. |
| Radix UI | 1.9.0 | 1.9.0 | not distributed yet | MIT | 2026-12-29 | [Upstream](https://registry.npmjs.org/radix-ui/1.9.0) | Accessible primitives for shadcn/ui. |
| Lucide React | 1.96.0 | 1.96.0 | not distributed yet | ISC | 2026-12-29 | [Upstream](https://registry.npmjs.org/lucide-react/1.96.0) | Interface and status icons. |
| clsx | 2.1.1 | 2.1.1 | not distributed yet | MIT | 2026-12-29 | [Upstream](https://registry.npmjs.org/clsx/2.1.1) | Conditional class composition. |
| Class Variance Authority | 0.7.1 | 0.7.1 | not distributed yet | Apache-2.0 | 2026-12-29 | [Upstream](https://registry.npmjs.org/class-variance-authority/0.7.1) | Component style variants. |
| Fontsource JetBrains Mono | 6.0.1 | 6.0.1 | not distributed yet | OFL-1.1 | 2026-12-29 | [Upstream](https://registry.npmjs.org/@fontsource-variable/jetbrains-mono/6.0.1) | Self-hosted monospace font. |
| Fontsource Inter | 6.0.1 | 6.0.1 | not distributed yet | OFL-1.1 | 2026-12-29 | [Upstream](https://registry.npmjs.org/@fontsource-variable/inter/6.0.1) | Self-hosted interface font. |
| TanStack Query | 5.108.7 | 5.108.7 | not distributed yet | MIT | 2026-12-29 | [Upstream](https://registry.npmjs.org/@tanstack/react-query/5.108.7) | Data fetching and caching. |
| TanStack Router | 1.171.0 | 1.171.0 | not distributed yet | MIT | 2026-12-29 | [Upstream](https://registry.npmjs.org/@tanstack/react-router/1.171.0) | Typed routes with search parameters. |
| TanStack Table | 8.21.3 |  | not distributed yet | MIT | 2026-12-21 | [Upstream](https://registry.npmjs.org/@tanstack/react-table/8.21.3) | Tables. |
| Recharts | 3.11.3 |  | not distributed yet | MIT | 2026-12-21 | [Upstream](https://registry.npmjs.org/recharts/3.11.3) | Charts. |
| React Hook Form | 7.93.0 |  | not distributed yet | MIT | 2026-12-21 | [Upstream](https://registry.npmjs.org/react-hook-form/7.93.0) | Forms. |
| Zod | 4.6.7 |  | not distributed yet | MIT | 2026-12-21 | [Upstream](https://registry.npmjs.org/zod/4.6.7) | Form validation. |
| i18next | 27.2.17 | 27.2.17 | not distributed yet | MIT | 2026-12-29 | [Upstream](https://registry.npmjs.org/i18next/27.2.17) | Translation resources and language selection. |
| react-i18next | 18.0.3 | 18.0.3 | not distributed yet | MIT | 2026-12-29 | [Upstream](https://registry.npmjs.org/react-i18next/18.0.3) | Brazilian Portuguese and English. |
| openapi-typescript | 7.13.0 | 7.13.0 | not distributed yet | MIT | 2026-12-30 | [Upstream](https://registry.npmjs.org/openapi-typescript/7.13.0) | Generates TypeScript types from OpenAPI. |
| TypeScript (OpenAPI generator) | 5.9.3 | 5.9.3 | not distributed yet | Apache-2.0 | 2026-12-30 | [Upstream](https://registry.npmjs.org/typescript/5.9.3) | Compiler API used by openapi-typescript during generation. |
| openapi-fetch | 0.17.0 | 0.17.0 | not distributed yet | MIT | 2026-12-30 | [Upstream](https://registry.npmjs.org/openapi-fetch/0.17.0) | Typed fetch client for the generated OpenAPI paths. |
| Vitest | 5.1.2 | 5.1.2 | not distributed yet | MIT | 2026-12-29 | [Upstream](https://registry.npmjs.org/vitest/5.1.2) | Unit tests. |
| jsdom | 31.3.0 | 31.3.0 | not distributed yet | MIT | 2026-12-29 | [Upstream](https://registry.npmjs.org/jsdom/31.3.0) | DOM environment for component tests. |
| Testing Library (React) | 16.3.3 | 16.3.3 | not distributed yet | MIT | 2026-12-29 | [Upstream](https://registry.npmjs.org/@testing-library/react/16.3.3) | Component tests. |
| Testing Library user-event | 14.6.15 | 14.6.15 | not distributed yet | MIT | 2026-12-29 | [Upstream](https://registry.npmjs.org/@testing-library/user-event/14.6.15) | Keyboard and pointer input in component tests. |
| MSW | 3.0.11 | 3.0.11 | not distributed yet | MIT | 2026-12-30 | [Upstream](https://registry.npmjs.org/msw/3.0.11) | Network mocking in tests. |
| Playwright Test | 1.66.0 | 1.66.0 | not distributed yet | Apache-2.0 | 2026-12-29 | [Upstream](https://registry.npmjs.org/@playwright/test/1.66.0) | Chromium keyboard, contrast, and CSP checks. |
| Lighthouse | 13.9.1 | 13.9.1 | not distributed yet | Apache-2.0 | 2026-12-29 | [Upstream](https://registry.npmjs.org/lighthouse/13.9.1) | Browser accessibility audit. |
| ESLint | 10.17.0 | 10.17.0 | not distributed yet | MIT | 2026-12-21 | [Upstream](https://registry.npmjs.org/eslint/10.17.0) | Linting. |
| Prettier | 3.10.3 | 3.10.3 | not distributed yet | MIT | 2026-12-21 | [Upstream](https://registry.npmjs.org/prettier/3.10.3) | Formatting. |

## Infrastructure

| Technology | Target version | Tested version | Distributed version | Upstream license | Verified (UTC) | Source | Reason or constraint |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Docker Engine | 29.10.2 |  | not distributed yet | [Apache-2.0](https://github.com/moby/moby/blob/docker-v29.10.2/LICENSE) | 2026-12-21 | [Upstream](https://docs.docker.com/engine/release-notes/29/#29102) | Local environment and sandbox. |
| Docker Compose | 5.8.1 |  | not distributed yet | Apache-2.0 | 2026-12-21 | [Release](https://github.com/docker/compose/releases/tag/v5.8.1), [Docker CLI history](https://docs.docker.com/compose/intro/history/) | Local environment and sandbox. Compose v5 continues the `docker compose` CLI introduced in v2. |
| Podman (rootless alternative) | 6.2.1 |  | not distributed yet | Apache-2.0 | 2026-12-21 | [Upstream](https://github.com/podman-container-tools/podman/releases/tag/v6.2.1) | Best-effort support for the local environment and sandbox. |
| Caddy | 2.11.9 | 2.11.9 | not distributed yet | Apache-2.0 | 2026-12-21 | [Upstream](https://github.com/caddyserver/caddy/releases/tag/v2.11.9) | Static SPA, proxy, headers and local TLS. |
| pre-commit | 4.7.0 | 4.7.0 | not distributed yet | [MIT](https://github.com/pre-commit/pre-commit/blob/v4.7.0/LICENSE) | 2026-12-28 | [Upstream](https://pypi.org/project/pre-commit/4.7.0/) | Installs and runs the local Git hooks. |
| pre-commit-hooks | 6.0.0 | 6.0.0 | not distributed yet | [MIT](https://github.com/pre-commit/pre-commit-hooks/blob/v6.0.0/LICENSE) | 2026-12-28 | [Upstream](https://github.com/pre-commit/pre-commit-hooks/releases/tag/v6.0.0) | Checks the size of staged files. |
| GitHub Actions | Managed service | Managed service | not distributed yet | — | 2026-12-30 | [GitHub Actions documentation](https://docs.github.com/en/actions/reference/security/secure-use#using-third-party-actions) | Hosts [Fast CI](../../.github/workflows/ci.yml) with the action revisions below. |
| `actions/checkout` | v7.0.1 | v7.0.1 | not distributed yet | [MIT](https://github.com/actions/checkout/blob/3d3c42e5aac5ba805825da76410c181273ba90b1/LICENSE) | 2026-12-30 | [Pinned commit `3d3c42e5aac5ba805825da76410c181273ba90b1`](https://github.com/actions/checkout/commit/3d3c42e5aac5ba805825da76410c181273ba90b1) | Checks out the revision under test. |
| `dorny/paths-filter` | v4.0.3 | v4.0.3 | not distributed yet | [MIT](https://github.com/dorny/paths-filter/blob/ceb8a2b8f2d89434be7ff52d3de7ec3738c5cc9d/LICENSE) | 2026-12-30 | [Pinned commit `ceb8a2b8f2d89434be7ff52d3de7ec3738c5cc9d`](https://github.com/dorny/paths-filter/commit/ceb8a2b8f2d89434be7ff52d3de7ec3738c5cc9d) | Selects fast checks by changed path. |
| `astral-sh/setup-uv` | v10.4.2 | v10.4.2 | not distributed yet | [MIT](https://github.com/astral-sh/setup-uv/blob/36300bab3f61b84e19f32b6bd26b7897f3c7e951/LICENSE) | 2026-12-30 | [Pinned commit `36300bab3f61b84e19f32b6bd26b7897f3c7e951`](https://github.com/astral-sh/setup-uv/commit/36300bab3f61b84e19f32b6bd26b7897f3c7e951) | Installs uv and caches Python dependencies for the application jobs. |
| `pnpm/action-setup` | v6.1.1 | v6.1.1 | not distributed yet | [MIT](https://github.com/pnpm/action-setup/blob/73e46992e05b19abd31f2f3c20e0e7370d762115/LICENSE.md) | 2026-12-30 | [Pinned commit `73e46992e05b19abd31f2f3c20e0e7370d762115`](https://github.com/pnpm/action-setup/commit/73e46992e05b19abd31f2f3c20e0e7370d762115) | Installs the workspace version of pnpm. |
| `actions/setup-node` | v7.2.0 | v7.2.0 | not distributed yet | [MIT](https://github.com/actions/setup-node/blob/8fccf151e3ba8038c300f83b40c8fd1e94f9c5ce/LICENSE) | 2026-12-30 | [Pinned commit `8fccf151e3ba8038c300f83b40c8fd1e94f9c5ce`](https://github.com/actions/setup-node/commit/8fccf151e3ba8038c300f83b40c8fd1e94f9c5ce) | Sets up Node.js and caches the pnpm store. |
| cosign | 3.1.6 |  | not distributed yet | Apache-2.0 | 2026-12-21 | [Upstream](https://github.com/sigstore/cosign/releases/tag/v3.1.6) | Verify signed images and binaries. |

## Scanners

| Technology | Target version | Tested version | Distributed version | Upstream license | Verified (UTC) | Source | Reason or constraint |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Semgrep CE | 1.189.0 |  | not distributed yet | [LGPL-2.1](https://github.com/semgrep/semgrep/blob/v1.189.0/LICENSE) (engine) | 2026-12-21 | [Upstream](https://github.com/semgrep/semgrep/releases/tag/v1.189.0) | SAST with ARGUS rules. The [Semgrep Rules License v1.0](https://semgrep.dev/legal/rules-license/) governs the Registry rules, which are for internal use only and are never redistributed. |
| Opengrep (alternative) | 2.2.0 |  | not distributed yet | LGPL-2.1 | 2026-12-21 | [Upstream](https://github.com/opengrep/opengrep/releases/tag/v2.2.0) | Compatible fork using the same adapter. |
| OSV-Scanner | 2.7.1 |  | not distributed yet | Apache-2.0 | 2026-12-21 | [Upstream](https://github.com/google/osv-scanner/releases/tag/v2.7.1) | `scan source`, `--format json` and an offline database. |
| Gitleaks | 8.30.1 | 8.30.1 | not distributed yet | MIT | 2026-12-28 | [Upstream](https://github.com/gitleaks/gitleaks/releases/tag/v8.30.1) | `dir`, `git`, `--redact` and `--report-format json/sarif`. |
| Trivy | 0.77.0 |  | not distributed yet | Apache-2.0 | 2026-12-21 | [Upstream](https://github.com/aquasecurity/trivy/releases/tag/v0.77.0) | The [March 2026 supply-chain incident](https://github.com/aquasecurity/trivy/security/advisories/GHSA-69fq-xp46-6x23) (CVE-2026-33634) compromised release 0.69.4, Docker Hub images 0.69.5 and 0.69.6, 76 of 77 `trivy-action` tags, and all seven `setup-trivy` tags present at the time. Verify versions and pin images by digest and actions by full commit SHA. |
| Syft | 1.57.2 |  | not distributed yet | Apache-2.0 | 2026-12-21 | [Upstream](https://github.com/anchore/syft/releases/tag/v1.57.2) | Emits CycloneDX up to 1.7. ARGUS generates 1.6 for interoperability and imports 1.4, 1.5, 1.6 and 1.7. |
| OWASP ZAP | 2.17.1 |  | not distributed yet | Apache-2.0 | 2026-12-21 | [Upstream](https://github.com/zaproxy/zaproxy/releases/tag/v2.17.1) | Baseline through the Automation Framework. Pin the `ghcr.io/zaproxy/zaproxy:stable` image by digest. |
| Greenbone Community | OpenVAS Scanner 23.54.0 and gvmd 26.46.0 |  | not distributed yet | [GPL-2.0 with component-specific terms](https://github.com/greenbone/openvas-scanner/blob/v23.54.0/README.md#license) (OpenVAS Scanner), [AGPL-3.0-or-later](https://github.com/greenbone/gvmd/blob/v26.46.0/README.md#license) (gvmd) | 2026-12-21 | [OpenVAS Scanner](https://github.com/greenbone/openvas-scanner/releases/tag/v23.54.0), [gvmd](https://github.com/greenbone/gvmd/releases/tag/v26.46.0) | Optional external lab. The lab delivery records the versions it runs. |

## Intelligence sources

The versions below identify the upstream contract or the dated source snapshot. Live feeds continue to update, and the provider records the source version for each retrieval under [ADR-015](decisions/README.md#adr-015).

| Source | Version or snapshot | Verified (UTC) | Source and access | Notes |
| --- | --- | --- | --- | --- |
| CISA KEV | Catalog `2026.12.16` | 2026-12-21 | [Official JSON feed](https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json), [dated mirror](https://github.com/cisagov/kev-data/blob/05bddeb99d70ac02aedb8dfc2066de14c9f89d50/known_exploited_vulnerabilities.json), [JSON schema](https://github.com/cisagov/kev-data/blob/05bddeb99d70ac02aedb8dfc2066de14c9f89d50/known_exploited_vulnerabilities_schema.json) | Check daily. `dueDate` is a reference for US federal agencies and imposes no obligation on ARGUS users. |
| FIRST EPSS | Model v5 (`v2026.06.15`), API v1 | 2026-12-21 | [FIRST data and model history](https://www.first.org/epss/data), [daily CSV](https://epss.empiricalsecurity.com/epss_scores-current.csv.gz), [API documentation](https://api.first.org/epss/), [16 Dec 2026 CSV](https://epss.empiricalsecurity.com/epss_scores-2026-12-16.csv.gz) | Import the daily CSV and use `https://api.first.org/data/v1/epss` only for point lookups. The dated CSV identifies model `v2026.06.15` in its header. |
| NVD | API 2.0 | 2026-12-21 | [NVD vulnerability API](https://nvd.nist.gov/developers/vulnerabilities) and [rate limits](https://nvd.nist.gov/developers/start-here) | `https://services.nvd.nist.gov/rest/json/cves/2.0`. Use `lastMod*` windows. Allow 5 requests per 30 s without a key and 50 with a key in the `apiKey` header. |
| CVE Program | CVE Services 2.9.4, CVE List V5, CVE Record Format 5.2.0 | 2026-12-21 | [CVE Services](https://github.com/CVEProject/cve-services/releases/tag/v2.9.4), [cvelistV5](https://github.com/CVEProject/cvelistV5), [record schema](https://github.com/CVEProject/cve-schema/releases/tag/v5.2.0), [CISA ADP Vulnrichment](https://github.com/cisagov/vulnrichment) | Use as a fallback when NVD has yet to analyze a CVE. |
| OSV | API v1 | 2026-12-21 | [OSV API](https://google.github.io/osv.dev/api/), [per-ecosystem dumps](https://google.github.io/osv.dev/data/#per-ecosystem-downloads) | `https://api.osv.dev/v1/` with `query`, `querybatch` and `vulns/{id}` for packages and aliases. |
| CWE | Catalog 5.1 | 2026-12-21 | [MITRE release announcement](https://cwe.mitre.org/news/archives/news2026.html), [official XML](https://cwe.mitre.org/data/xml/cwec_v5.1.xml.zip) | Names and categories. |

## Standards

| Standard | Version or edition | Verified (UTC) | Source | ARGUS use |
| --- | --- | --- | --- | --- |
| SARIF | 2.1.0 | 2026-12-21 | [OASIS specification](https://docs.oasis-open.org/sarif/sarif/v2.1.0/os/sarif-v2.1.0-os.html) | Scanner results format. |
| CycloneDX | 1.4, 1.5, 1.6 and 1.7 | 2026-12-21 | [CycloneDX specifications](https://cyclonedx.org/specification/overview/) | Import all four versions and generate 1.6. |
| CVSS | 3.1 and 4.0 | 2026-12-21 | [FIRST 3.1 specification](https://www.first.org/cvss/v3.1/specification-document), [FIRST 4.0 specification](https://www.first.org/cvss/v4.0/specification-document) | Vulnerability scoring formats. |
| PURL | ECMA-427, 2nd edition | 2026-12-21 | [Ecma specification](https://ecma-international.org/publications-and-standards/standards/ecma-427/) | Package identifiers. |
| CPE | 2.3 | 2026-12-21 | [NIST CPE specifications](https://csrc.nist.gov/projects/security-content-automation-protocol/specifications/cpe) | Platform identifiers. |
| CWE | Catalog 5.1 | 2026-12-21 | [MITRE release announcement](https://cwe.mitre.org/news/archives/news2026.html) | Weakness names and categories. |
| OWASP Top 10 | 2025 edition | 2026-12-21 | [OWASP Top 10](https://top10.owasp.org/2025/) | Web application risk categories. |
| OWASP ASVS | 5.0.0 | 2026-12-21 | [OWASP ASVS](https://asvs.owasp.org/) | Hardening checklist before v1.0. |
