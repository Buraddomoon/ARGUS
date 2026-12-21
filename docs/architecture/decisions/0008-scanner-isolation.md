# ADR-008: Scanners in ephemeral containers through an isolated runner

## Status

Accepted

## Date

2026-12-16

## Context

Treat analyzed code as potentially malicious. Exposed services must never mount the Docker socket, and scanner containers must receive no ARGUS secrets. See the [trust boundaries in the threat model](../../security/threat-model.md#trust-boundaries).

## Decision

- The isolated `runner` service has no database credentials or published ports and talks to a container engine. A rootless engine is recommended. The runner consumes only the `sandbox` queue, as defined in [ADR-007](0007-queues.md).
- Run each scanner in an ephemeral container with `--network none`. The only exception is the authorized DAST lab on its isolated network. Use a read-only root filesystem, tmpfs for temporary writes, a non-root user, `--cap-drop ALL`, `no-new-privileges`, CPU, memory and process (`pids`) limits, a per-tool timeout and an output size ceiling. Mount the analyzed code read-only.
- Define scanner specifications in a code allowlist. Each specification pins the image by digest and fixes the argument vector (`argv`). Reject free-form user arguments.
- The runner enforces each tool's timeout and kills its container when the deadline expires. If the runner stops responding, the worker watchdog waits until the deadline plus a grace period, then marks the tool execution failed and removes the container by label.
- The runner never accesses the database. It returns the tool result (status, duration, exit code, version and output paths) as the RQ job result. The worker records the tool result on `ScannerExecution`.
- The runner and the watchdog each report any container or workspace cleanup they perform. The runner includes its cleanup outcome in the RQ job result. The worker records the outcomes for both the container and workspace on `ScannerExecution`, whether the runner or the watchdog performed the cleanup.
- Keep operational evidence, such as logs and timings, with the deliveries that implement the decision.

## Alternatives considered

- **Run scanners as subprocesses in the worker.** This provides no real isolation from the worker.
- **Use privileged Docker-in-Docker.** This increases the attack surface.
- **Require gVisor or Firecracker.** Either adds too much overhead for the local environment today. Both remain options for stronger isolation in the future.

## Consequences

- The runner boundary and per-container controls provide strong, explainable isolation for untrusted code.
- A compromised runner means a compromised container engine. See the [accepted residual risks in the threat model](../../security/threat-model.md#accepted-residual-risks).
- The deliveries that cite this decision implement it. Changes to the decision require a new ADR that supersedes this one.
