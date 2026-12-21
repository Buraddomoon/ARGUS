# STRIDE threat model

## Protected assets

- Credentials and sessions
- The organization's map of weaknesses (findings, assets, exposure)
- Snapshots of analyzed code
- Integration tokens
- The audit trail
- The integrity of priorities and exceptions

## Trust boundaries

Boundaries 10a and 10b describe the webhook and SMTP paths of boundary 10, respectively.

| ID | Boundary | Trust and controls |
|---|---|---|
| 1 | Browser ↔ `web`/`api` | `web` proxies `/api`. Browser sessions use HttpOnly, Secure, SameSite cookies and rotation at login. Writes require CSRF protection and the API enforces authorization. |
| 2 | CLI/CI ↔ `api` | Clients use HTTPS and scoped, expiring opaque tokens stored as hashes. The API enforces authorization. |
| 3 | `api`/`worker` ↔ PostgreSQL/Redis | The API and worker use PostgreSQL and Redis on the backend network. The runner has no database credentials. |
| 4 | `worker` ↔ `runner` | The worker sends tool specifications and workspace paths through the Redis `sandbox` queue. The runner returns the result through Redis and receives no application secrets. |
| 5 | `runner` ↔ scanner container | The runner uses allowlisted images by digest and fixed arguments. Ephemeral containers run non-root with read-only roots, dropped capabilities, resource limits and no network except the isolated DAST lab. |
| 6 | Scanner ↔ analyzed code | Treat the code as malicious. Mount the authorized commit snapshot read-only and keep repository hooks, builds, submodules and filters from running. |
| 7 | Server ↔ external intelligence sources and GitHub | The egress guard restricts requests to allowlisted destinations. Intelligence lookups use public identifiers. GitHub access uses read-only, least-privilege credentials. |
| 8 | Report uploads ↔ import pipeline | Treat uploads as untrusted. Enforce size and decompression limits, detect formats from content, parse safely and record the hash and origin of every import. The server renormalizes CLI bundles. |
| 9 | ZAP ↔ lab target | Run baseline/passive scans only against authorized targets on the isolated DAST lab network, which has no route outside. |
| 10a | Server ↔ webhook endpoint | Send signed webhook deliveries to registered endpoints through the egress guard's HTTP request path. Recheck redirects against the egress policy. |
| 10b | Server ↔ SMTP server | Deliver optional email through the egress guard's TLS connection path to the configured SMTP destination. |
| 11 | Server ↔ Greenbone GMP host | Use the egress guard's TLS connection path to the configured GMP host. A minimal, read-only account retrieves existing reports. ARGUS never starts Greenbone scans. |

The architecture overview shows the [system context](../architecture/overview.md#context), [containers](../architecture/overview.md#containers) and [network layout](../architecture/overview.md#networks-and-trust). Outbound connection rules are specified in [the shared egress guard issue (#346)](https://github.com/Buraddomoon/ARGUS/issues/346). The Greenbone integration follows [ADR-030 (#44)](https://github.com/Buraddomoon/ARGUS/issues/44).

## STRIDE threats and controls

| Threat | Example in ARGUS | Controls |
|---|---|---|
| **S**poofing | Session theft; leaked CI token | HttpOnly/SameSite cookie, rotation, CSRF; hashed, scoped, expiring tokens; MFA |
| **T**ampering | Silent priority change; repository with hooks/symlinks; forged report | Justified, audited overrides; `git archive` snapshot without hooks; hash and origin of every import; the server renormalizes CLI bundles |
| **R**epudiation | “I never approved that risk” | Insert-only audit with actor, origin and diff |
| **I**nformation disclosure | Detected secret displayed; IDOR on findings; report with source code | HMAC + mask; scope-based authorization; reports without secrets or code; redacted logs |
| **D**enial of service | Zip bomb; huge scanner output; repository with millions of files | Upload, decompression, output, CPU, memory and time limits; bounded queue concurrency |
| **E**levation of privilege | Scanner container escape; self-promotion; Semgrep rule with code | Container without network, read-only, non-root, cap-drop, runner without database; tested RBAC matrix; rule packs are validated YAML only |

## Abuse cases that become tests

- Repositories with a symlink to `/etc/passwd`, `.git/hooks/post-checkout`, a submodule pointing to the network, a `.gitattributes` filter, a 5 GB file or a `../` file name.
- A scanner that prints 2 GB, loops or tries to reach the network.
- Greenbone XML with an external entity or exponential expansion; CSV with `=HYPERLINK(...)`.
- Webhooks or DAST targets pointing to `169.254.169.254`, `localhost`, internal networks, DNS rebinding or out-of-scope redirects.
- `<script>`/Markdown in finding messages.
- An Owner reading another owner's finding; a Viewer calling a write endpoint.
- Tokens in GitHub clone logs; detected secrets in notifications.
- A tampered scanner image (digest and signature verified before use).

## Accepted residual risks

- The `runner` controls the container engine, so a compromised runner compromises the host. Mitigations include a rootless engine, a runner without ports or secrets, and explicit documentation. [ADR-008 (#22)](https://github.com/Buraddomoon/ARGUS/issues/22) accepts this risk.
- Lookups to NVD/EPSS/OSV reveal which public CVEs/packages interest the instance. ARGUS supports offline operation with a snapshot. [ADR-015 (#29)](https://github.com/Buraddomoon/ARGUS/issues/29) accepts this risk.

In `docs/`, each security commitment also appears next to the domain it affects and points back to the threat model.
