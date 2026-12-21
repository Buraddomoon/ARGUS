# STRIDE threat model

## Protected assets

- Credentials and sessions
- The organization's map of weaknesses (findings, assets, exposure)
- Snapshots of analyzed code
- Integration tokens
- The audit trail
- The integrity of priorities and exceptions

## Trust boundaries

1. browser ↔ `web`/`api` · 2. CLI/CI ↔ `api` · 3. `api`/`worker` ↔ PostgreSQL/Redis · 4. `worker` ↔ `runner` · 5. `runner` ↔ scanner container · 6. scanner ↔ **analyzed code (assumed malicious)** · 7. server ↔ external intelligence sources and GitHub · 8. report uploads (untrusted) · 9. ZAP ↔ lab target · 10. webhook/SMTP egress.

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
