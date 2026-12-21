# ADR-003: Monorepo with uv workspace and pnpm

## Status

Accepted

## Date

2026-12-16

## Context

The server, CLI, and web application share contracts. The server and local CLI also reuse the same normalization logic and scanner adapters. The repository layout needs to support coordinated changes to that shared code and to both clients.

## Decision

- Use one repository with `apps/server`, `apps/cli`, and `apps/web` for the applications, and `packages/core` and `packages/scanners` for the shared Python libraries. Keep container image definitions in `scanners/`, demo assets in `demo/`, test fixtures in `fixtures/`, infrastructure configuration in `infra/`, and documentation in `docs/`. See the [monorepo layout](../overview.md#monorepo-layout).
- The server and local CLI use `argus_core` from `packages/core` and the installable `argus_scanners` library from `packages/scanners`. The scanner library contains adapters, importers, and executors. The top-level `scanners/` directory contains only scanner container image definitions.
- Manage Python projects in one uv workspace with one lockfile. Manage the web application with pnpm.
- Provide the root `Makefile` targets `check`, `test`, `fmt`, `up`, and `down`. The [Local checks section of CONTRIBUTING.md](../../../CONTRIBUTING.md#local-checks) defines the developer commands.

## Alternatives considered

- **Separate repositories.** Coordinating versions across repositories adds overhead and increases the risk of contract drift.
- **Poetry or pip-tools.** Both were rejected as slower options that lack an equivalent native workspace.

## Consequences

- One pull request can change the shared contract and update both clients together.
- CI must use path filters so a change runs only the relevant checks.
- The deliveries that cite this decision implement it. Any change to the decision requires a new ADR that supersedes this one.
