# ADR-017: Server-side web sessions and scoped opaque tokens for CLI/CI, with Argon2id

## Status

Accepted

## Date

2026-12-16

## Context

The web application and the connected CLI authenticate against the same backend. CI also needs scoped credentials for non-interactive requests. ARGUS must be able to revoke credentials immediately. Stateless JWTs are hard to revoke before they expire and can leak into logs.

## Decision

- **Web sessions.** Keep state on the server in Redis or PostgreSQL. Use a session cookie with `HttpOnly`, `Secure`, and `SameSite=Strict`, require a CSRF token on write requests, and enforce both idle and absolute expiry. When a session expires, send the user to login and return them to the original page after successful sign-in. A pending mandatory password change blocks every other authenticated action. The first password change after bootstrap must happen on the web before CLI login is available. [Web login and route guards (#68)](https://github.com/Buraddomoon/ARGUS/issues/68)
- **CLI and CI tokens.** Use scoped, expiring, revocable opaque tokens with an identifiable prefix. Persist only a hash of the token secret and keep token values out of logs. `argus login` exchanges credentials for a personal token through `POST /auth/tokens/self`. This is the sole CLI issuance flow. An expired or revoked token causes the CLI to exit with code `4` and tell the user to run `argus login`. [Authentication API (#67)](https://github.com/Buraddomoon/ARGUS/issues/67), [CLI login (#69)](https://github.com/Buraddomoon/ARGUS/issues/69), [CLI exit codes](../../development/cli.md#exit-codes)
- **Passwords and MFA.** Hash passwords with Argon2id and add TOTP MFA before v1.0. When MFA is required for the account, the web prompts for the second factor at login and `argus login` prompts for the TOTP code. Tokens already issued remain valid until they expire or are revoked. [TOTP MFA (#326)](https://github.com/Buraddomoon/ARGUS/issues/326)

## Alternatives considered

- **Stateless JWTs.** Revocation before expiry is difficult.
- **Mandatory OIDC.** Requiring an identity provider complicates the initial self-hosted setup. OIDC remains an option for a later release.

## Consequences

- Session and token revocation take effect immediately. The server must reject revoked credentials on subsequent requests, even if their expiry has yet to be reached.
- The web authentication path depends on the server-side session store. The API enforces token scopes and expiry for CLI and CI requests. [REST API conventions](../../api/rest-v1.md#conventions)
- The deliveries that cite this decision implement it. Any change to the decision requires a new ADR that supersedes this one.
