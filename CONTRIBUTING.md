# Contributing to ARGUS

ARGUS follows the working standard of [Rukko-Studios/Iron-Veins](https://github.com/Rukko-Studios/Iron-Veins). The decision behind these rules is ADR-025 ([#39](https://github.com/Buraddomoon/ARGUS/issues/39)); the work itself is planned in the issues, starting at the map, [issue #1](https://github.com/Buraddomoon/ARGUS/issues/1).

> **Project status:** planning complete, implementation not started. The `make` targets below are the target developer commands; they arrive with #46 and #49.

## Contents

- [Rules that always apply](#rules-that-always-apply)
- [Before you start](#before-you-start)
- [Branches](#branches)
- [Working on one issue](#working-on-one-issue)
- [Commits](#commits)
- [Opening a pull request](#opening-a-pull-request)
- [Pull request template](#pull-request-template)
- [Review, merge and closing the issue](#review-merge-and-closing-the-issue)
- [Issues that close without a pull request](#issues-that-close-without-a-pull-request)
- [Definition of Done](#definition-of-done)
- [Writing an issue](#writing-an-issue)
- [Documentation](#documentation)
- [Local checks](#local-checks)
- [Reporting a security problem](#reporting-a-security-problem)

## Rules that always apply

- **The repository is public.** Never commit or paste a secret, real data, a corporate report or a sensitive capture — not in Git, logs, issues or pull requests.
- **Nothing invented.** No fictitious scanner result, CVE, EPSS, KEV, evidence or dashboard number presented as real. Demo data is always marked as demonstration data.
- **Authorized targets only.** Scanners run only on authorized roots and targets. No network scanning, no active DAST and no change to a production system.
- **Analyzed content is untrusted.** Repositories, images, reports and scanner output are treated as potentially malicious, in code and in tests.

## Before you start

1. Pick an issue whose blockers are all closed. Blockers are the native **blocked by** links shown on the issue and listed in its **Dependencies** section; the suggested order is in #1.
2. Read the issue, the map #1, the README sections and the ADRs it cites. Do not rely on earlier conversations: the issue and the documents are the source.
3. Check whether the issue needs an owner decision (label `decision:owner`). If it does, the decision must be recorded on the issue before the action.
4. Work only on the scope of that issue. Anything else — a bug you found, a missing contract, a better idea — becomes a comment on the issue or a new issue, never extra changes in your pull request.

## Branches

- `main` is the only long-lived branch. It holds the integrated, reviewed state. There is no `dev` branch for now (owner's decision of 16 Dec 2026).
- Every issue gets its own branch, created from an updated `origin/main`:

  ```text
  <prefix>/<subject>-issue-<n>
  ```

  | Prefix | Use |
  |---|---|
  | `feat/` | a new capability |
  | `fix/` | a correction |
  | `refactor/` | a change of structure without a change of behavior |
  | `chore/` | tooling, CI, dependencies |
  | `docs/` | documentation only |
  | `test/` | tests only |

  Example: `feat/asset-resolver-issue-89`.
- Nobody commits or pushes directly to `main`. No force push and no history rewrite on shared branches. Only the owner merges.

## Working on one issue

```bash
git fetch origin
git status                                   # start from a clean checkout
git switch -c feat/asset-resolver-issue-89 origin/main
# ... change only the scope of the issue ...
make check                                   # lint, types and fast tests
git diff --check                             # no whitespace errors
git add -p                                   # review what you stage
git commit
git push -u origin feat/asset-resolver-issue-89
```

Use a separate worktree (`git worktree add`) if you need to keep other local work untouched. Before pushing, review the staged diff, run the tests the issue's **Test strategy** asks for and update the documentation the change affects.

## Commits

- One logical change per commit; the branch can have several commits.
- The subject starts with the issue's type tag and an imperative sentence, at most about 72 characters: `[FEAT] Resolve assets by strong identifiers first`.
- The body explains what changed and why, and ends with `Refs #<n>`.
- Never commit generated secrets, `.env` files, real reports or large binaries.

## Opening a pull request

- **One pull request per issue**, from the issue branch to `main`.
- **Title:** exactly the title of the issue, for example `[FEAT] Implement AssetResolver with confidence levels`.
- **First line of the body:** `Refs #<n>`. Do not use `Closes`, `Fixes` or `Resolves`: the issue is closed by hand after the change is confirmed in `main`.
- **Body:** the template below, with every section filled. Write “not applicable” with a reason instead of deleting a section.
- **Evidence is mandatory.** Paste the commands you ran and their real results (or link the CI run). A fixture is not proof of a real environment; a test that was not run is listed as pending, never as passed.
- Open it as a **draft** while work is in progress and mark it ready only when the acceptance criteria of the issue are met.
- Keep it small and inside the issue's scope. If the issue turns out to be too big, stop and propose a split on the issue.
- If the change alters a contract, a boundary or a persisted format, say so in *Summary and technical decisions* and point to the ADR that records it (a new ADR supersedes an old one).
- A change to the OpenAPI regenerates both clients (web and CLI) in the same pull request.

## Pull request template

```markdown
Refs #___

## Issue and target

Issue #___ · base: main · branch: <prefix>/<subject>-issue-<n>

## Summary and technical decisions

What was delivered, which contracts changed and why these choices were made.
Link the ADR when a decision was recorded or superseded.

## Affected systems and files

Modules, migrations, endpoints, screens, commands, formats and documentation touched.

## Tests and evidence

Environment (OS, versions), the commands run and their real results; CI run links;
captures or reports when they help. List anything not tested as pending.

## Risks and limitations

Impact on existing data, on other modules and on recovery; known limitations.

## Manual validation

Steps the reviewer can follow and the observable result expected at each step.
The owner performs the integration.
```

## Review, merge and closing the issue

1. The owner reviews the pull request. Answer the review with new commits on the same branch; do not open a second pull request for the same issue.
2. Only the owner merges.
3. After the merge, record on the issue the pull request and the integration SHA in `main`.
4. Close the issue by hand as completed. An issue never closes before its change is in `main`.

## Issues that close without a pull request

- **Acceptance issues** (`[QA] Accept …`) contain no code. When all their blockers are closed, the assignee records on the issue the integration SHA in `main` and an evidence index with one entry per acceptance criterion (command and result, pull request or capture), produced on that SHA. A versioned record, when needed, goes to `docs/validation/` through a separate documentation pull request.
- **Record-only issues** — #289, #339, #341 and #351 — record their results on the issue they name, without a pull request, so the SHA being verified does not change.
- **Releases:** #338 approves one release-candidate SHA on `main`, frozen after the last pull request of the release; #351 tags exactly that SHA and publishes the release, only with the owner's explicit authorization.

## Definition of Done

- [ ] Acceptance criteria demonstrated, with test results on the pull request.
- [ ] Documentation, decisions, limitations and relevant sources and licenses checked.
- [ ] Human review accepted and the change verified in `main`.
- [ ] The integration reference (pull request and SHA in `main`) recorded on the issue, which is then closed by hand as completed.

## Writing an issue

- Issues are flat (no parent/child hierarchy). The title is one of `[ARCH]`, `[FEAT]`, `[SEC]`, `[QA]`, `[DESIGN]` or `[DOCS]` followed by an imperative sentence.
- Body sections, in this order: Objective · Context · Dependencies · Included scope · Excluded scope · Requirements · Affected modules · Deliverables · Acceptance criteria · Test strategy · Definition of Done · Priority · Complexity · Milestone.
- Keep only what is specific to the issue: the observable result, the boundary with neighbor issues, the contract it changes and how it is proven locally (commands and expected results). Common rules, exclusions and the Definition of Done are written once in #1 and referenced.
- Dependencies are native **blocked by** links, and they are mandatory.

| Label | Meaning |
|---|---|
| `priority:P0` | critical unblocker or indispensable acceptance |
| `priority:P1` | needed by the domain; order by dependencies |
| `priority:P2` | expansion or conditional work |
| `complexity:S` / `M` / `L` | relative size |
| `phase:foundation` | part of the Platform foundation milestone |
| `area:*` | discipline (api, backend, web, cli, security, …) |
| `decision:owner` | needs a decision of the owner recorded on the issue |

`priority:P0–P2` is **development** priority (the order of work). It is unrelated to the **risk** priority P0–P4 that ARGUS computes for a finding.

## Documentation

- The README is the baseline until each section moves to `docs/` through its issue (see the README *Documentation map*).
- A pull request that creates a document under `docs/` adds its own row to `docs/README.md` in the same pull request and edits no other row.
- The ADR index and the README decision table are edited only by #343 and #14.
- Keep existing anchors when you edit a README section; issues link to them.

## Local checks

Target commands (delivered by #46 and #49):

| Command | What it does |
|---|---|
| `make check` | ruff, mypy, ESLint, tsc and the fast tests |
| `make test` | the full local test suite |
| `make fmt` | formatting |
| `make up` / `make down` | start and stop the local stack |

Suites that share PostgreSQL or Redis run one at a time, never in parallel. CI runs the fast checks on every pull request to `main`; integration, scanner and end-to-end suites run manually or on a schedule (#61).

## Reporting a security problem

Do not open a public issue for a vulnerability in ARGUS itself. Report it privately to the repository owner; `SECURITY.md` (#47) will describe the channel and what never to send.
