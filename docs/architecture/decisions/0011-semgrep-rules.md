# ADR-011: Semgrep CE with ARGUS rules, no Registry redistribution, and Opengrep as an alternative

## Status

Accepted

## Date

2026-12-16

## Context

ARGUS is a public project that requires static application security testing (SAST) with Semgrep Community Edition (CE). The engine is licensed under LGPL-2.1. Semgrep-maintained Registry rules have separate terms that restrict use to internal business purposes and prohibit redistribution. [Semgrep licensing](https://docs.semgrep.dev/licensing) · [Semgrep Rules License v1.0](https://semgrep.dev/legal/rules-license/)

## Decision

- Use Semgrep CE as the supported SAST engine. [#119](https://github.com/Buraddomoon/ARGUS/issues/119) delivers the initial adapter. ARGUS maintains its own rule pack for Python, JavaScript and TypeScript, Java, and C# under the [repository license](../../../LICENSE). Version each pack and record its content hash.
- Run Semgrep CE with local rule files, `--metrics=off`, and without logging in. Server scans follow the network isolation in [ADR-008](0008-scanner-isolation.md). See the [Semgrep metrics documentation](https://docs.semgrep.dev/metrics).
- Make Registry packs available only through an optional sync that an operator triggers on their own ARGUS instance. The sync runs separately from scans and records each pack's version and origin. Keep these packs in instance storage for internal use. ARGUS never redistributes Registry rules through the repository, published images, exports, or bundles. [#348](https://github.com/Buraddomoon/ARGUS/issues/348) delivers the sync during hardening before the [v1.0 release candidate](https://github.com/Buraddomoon/ARGUS/issues/338). It is off by default and outside the first functional release.
- Keep the adapter compatible with Opengrep as a future alternative. Opengrep remains untested for v1.0. Declare it supported only after an equivalence test shows that both engines produce the same findings on the lab sample using the same rule pack. [Opengrep license (LGPL-2.1)](https://github.com/opengrep/opengrep/blob/main/LICENSE)

## Alternatives considered

**Bundle `p/default` in the published image.** That would redistribute Semgrep-maintained rules in violation of the rules license.

## Consequences

- Initial SAST coverage is lower than with the full Registry. Document this in the product limitations.
- ARGUS rule packs are versioned artifacts with tests.
- The deliveries that cite this decision implement it. Changes to the decision require a new ADR that supersedes this one.
