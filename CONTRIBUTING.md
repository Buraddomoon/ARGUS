# Contributing to ARGUS

How to work on ARGUS: choosing an issue, branches, commits, pull requests and issues.

> **Project status:** the monorepo and developer checks are available. See [Local checks](#local-checks) for setup and local stack status.

Agent sessions start with [AGENTS.md](AGENTS.md).

## Contents

- [Rules that always apply](#rules-that-always-apply)
- [Choosing an issue](#choosing-an-issue)
- [Checking dependencies](#checking-dependencies)
- [Issues that close without a pull request](#issues-that-close-without-a-pull-request)
- [Branches](#branches)
- [Working on one issue](#working-on-one-issue)
- [Documentation](#documentation)
- [Changelog](#changelog)
- [Local checks](#local-checks)
- [Commits](#commits)
- [Opening a pull request](#opening-a-pull-request)
- [Pull request template](#pull-request-template)
- [Review, merge and closing the issue](#review-merge-and-closing-the-issue)
- [Definition of Done](#definition-of-done)
- [Writing an issue](#writing-an-issue)
- [Reporting a security problem](#reporting-a-security-problem)

## Rules that always apply

- **The repository is public.** Never commit or paste a secret, real data, a corporate report or a sensitive capture — not in Git, logs, issues or pull requests.
- **Nothing invented.** No fictitious scanner result, CVE, EPSS, KEV, evidence or dashboard number presented as real. Demo data is always marked as demonstration data.
- **Authorized targets only.** Scanners run only on authorized roots and targets. No network scanning, no active DAST and no change to a production system.
- **Analyzed content is untrusted.** Repositories, images, reports and scanner output are treated as potentially malicious, in code and in tests.

## Choosing an issue

Every piece of work is an issue, and together the issues describe the whole plan. There are many of them, but at any moment only a few are available — those are the ones to look at.

- **The number is not the order.** An issue's number says when it was written, not when it can be done.
- **Dependencies decide what is available.** An issue can start only when every issue that blocks it is closed (see [Checking dependencies](#checking-dependencies)).
- **Priority chooses among available issues.** Prefer `priority:P0`, then `P1`, then `P2`. This is development priority, unrelated to the P0–P4 risk priority that ARGUS computes for a finding.
- **Some issues need the owner first.** When an issue has the label `decision:owner`, the owner's decision must be recorded on the issue before the work starts.
- **The milestone gives the version.** Milestones 1–6 build the first functional release; milestones 7–9 build v1.0.
- **The kind of delivery matters.** Most issues are delivered by a pull request; acceptance and some verification issues are not (see [Issues that close without a pull request](#issues-that-close-without-a-pull-request)).

The issue pinned at the top of the [issue list](https://github.com/Buraddomoon/ARGUS/issues) is the map of the project. It gives one valid order of work and the rules shared by every issue.

Before starting, read the issue and the README sections, requirements and architecture decisions it cites — the README section *How the references connect* shows how they relate. The issue and the documents are the source; nothing else is assumed.

## Checking dependencies

- Dependencies are **blocked by** links, shown on the issue page and also listed in its **Dependencies** section.
- An issue is available when every blocker is closed. A blocker is closed only after its change is in `main`, so you always build on integrated work.
- Example: if issue A is blocked by B and C, A waits until both are closed; meanwhile B and C can be done in parallel by different people.
- If you find a dependency that is missing, comment on the issue instead of working around it.

## Issues that close without a pull request

Most issues change files and are delivered by one branch and one pull request. Three kinds do not, so check this before creating a branch:

- **Acceptance issues** (`[QA] Accept …`) contain no code. When all their blockers are closed, record on the issue the commit SHA in `main` and an evidence index with one entry per acceptance criterion (command and result, pull request or capture), produced on that commit. List open items and leave the issue open while any of them blocks acceptance. A versioned record, when needed, goes to `docs/validation/` through a separate documentation pull request.
- **Some verification issues** record their results on the issue they verify, without a pull request, so the commit being verified does not change. Their Definition of Done says so.
- **Releases:** a release candidate is approved on one frozen commit of `main`; the tag and the release are then published from that same commit, only with the owner's authorization.

## Branches

- `main` is the only long-lived branch. It holds the integrated, reviewed state.
- Every issue delivered by a pull request gets its own branch, created from an updated `origin/main`:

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
- **Prefix and title tag are different things.** The tag in the issue title (`[ARCH]`, `[FEAT]`, `[SEC]`, `[QA]`, `[DESIGN]`, `[DOCS]`) classifies the issue; the branch prefix describes the change the branch makes. An `[ARCH]` issue that adds a new capability uses `feat/`; a `[QA]` issue that only adds tests uses `test/`.
- Nobody commits or pushes directly to `main`. No force push and no history rewrite on shared branches. Only the owner merges.

## Working on one issue

Work only on the scope of the issue. Anything else — a bug you found, a missing contract, a better idea — becomes a comment or a new issue, never extra changes in your pull request.

```bash
git fetch origin
git status                                   # start from a clean checkout
git switch -c feat/asset-resolver-issue-89 origin/main
# ... change only the scope of the issue ...
git diff --check                             # no whitespace errors
make check                                   # lint, types and fast tests (see Local checks)
git add -N path/to/new_file.py               # new files: make them visible to git add -p
git add -p                                   # review every change you stage
git diff --staged                            # check exactly what the commit will contain
git commit
git push -u origin feat/asset-resolver-issue-89
```

`git add -p` only offers changes to files Git already tracks; `git add -N` (intent to add) registers a new file without its content, so it appears in `git add -p` and is reviewed like the rest.

Use a separate worktree (`git worktree add`) if you need to keep other local work untouched. Before pushing, run the tests the issue's **Test strategy** asks for and update the documentation the change affects.

## Documentation

- The README is the reference until each part moves into its own file under `docs/`.
- A pull request that creates a Markdown document under `docs/` adds its row to [the documentation index](docs/README.md) in the same pull request. Add rows for individual decision records to the [architecture decision index](docs/architecture/decisions/README.md).
- Keep the index change to the new document's row and put the relative file link in the `Path` column. The [documentation link check](README.md#documentation-link-check) requires each file to have a row in its index.
- Keep existing headings and anchors when you edit a README section; issues and other documents link to them.

## Changelog

In the same pull request as a user- or contributor-visible change, add a short entry under `Unreleased` in [CHANGELOG.md](CHANGELOG.md). Use the relevant Keep a Changelog category: Added, Changed, Deprecated, Removed, Fixed or Security. During release preparation, move the entries into a section headed by the approved version and release date, and keep an `Unreleased` section at the top.

## Local checks

From the repository root, use Python 3.14.11 with uv 0.13.17 or later, Node.js 26 with pnpm 12.30.0, and Make. Install both workspaces on a fresh checkout:

```bash
uv sync
pnpm install
uv tool install pre-commit==4.7.0
make install-hooks
```

| Command | What it does |
|---|---|
| `make install-hooks` | Install the local Git pre-commit hook and prepare its pinned dependencies. The first installation needs network access. |
| `make check` | Check server import boundaries, run Ruff, strict mypy, ESLint for JavaScript, strict TypeScript, formatting checks, fast pytest and Vitest tests, and the documentation link check. |
| `make test` | Run the full local pytest suite. |
| `make fmt` | Format Python files with Ruff and workspace configuration with Prettier. |
| `make generate` | Regenerate the CLI Python models and web TypeScript types from one FastAPI OpenAPI export. |
| `make up` / `make down` | Start and stop Caddy, the API, the RQ worker and cron, PostgreSQL and Redis in the `core` profile. See the [local Compose setup](infra/README.md) for configuration and profile status. |
| `make smoke` | Verify the disposable `core` stack through the CLI and Chromium. See the [local smoke test](infra/README.md#run-the-smoke-test). |

Keep server domain packages under `argus_server.modules`. Every directory containing Python modules and its parent packages under `argus_server` need an `__init__.py` so the import checker can analyze the full package tree. A domain imports another domain through its `service` layer. Only code in the owning domain may import its `repository` layer.

For local Compose overrides, copy `.env.example` to `.env` in the repository root and set the documented values. Compose loads that file when present, and Git ignores it.

The hook checks staged Python files under `apps/`, `packages/`, `scripts/` and `tests/` with Ruff and mypy, and staged web files and workspace configuration with ESLint or Prettier where supported. It scans the staged diff with Gitleaks and blocks files over 500 KiB and forcibly staged `.env` or `.env.*` files. The root `.env.example` template may be committed. Run `pre-commit run` to check staged changes before committing and `make check` for workspace-wide validation.

For an intentionally synthetic lab finding, get a reviewed exception in [`.gitleaks.toml`](.gitleaks.toml) that matches both the exact path under `demo/` or `fixtures/` and the exact fake value. Keep inline suppressions and `.gitleaksignore` out of the repository.

Before asking for review, run `git diff --check` and check the GitHub preview of changed Markdown files for tables, links and diagrams. The [documentation link check](README.md#documentation-link-check) also runs by itself.

Suites that share PostgreSQL or Redis run one at a time, never in parallel. [Fast CI](docs/development/testing.md#economical-ci) runs on pull requests to `main` and pushes to `main`, selecting checks by changed path. Integration, scanner and end-to-end suites run manually or on a schedule.

## Commits

- One logical change per commit; a branch can have several commits.
- The subject starts with the issue's type tag and an imperative sentence of about 72 characters at most.
- The body explains what changed and why, and ends with `Refs #<n>`.
- Never commit secrets, `.env` files, real reports or large binaries.

Example, for the `[ARCH]` issue *Implement AssetResolver with confidence levels*:

```text
[ARCH] Resolve assets by strong identifiers first

Match an observation to an asset by image digest, repository URL, PURL,
external scanner ID or MAC before trying weak identifiers, and return the
confidence level with the result. Weak identifiers alone never merge two
assets; a conflict goes to the identity review queue.

Refs #<n>
```

## Opening a pull request

- **One pull request per issue**, from the issue branch to `main`.
- **Title:** exactly the title of the issue, for example `[ARCH] Implement AssetResolver with confidence levels`.
- **First line of the body:** `Refs #<n>`. Do not use `Closes`, `Fixes` or `Resolves`: the issue is closed by hand after the change is confirmed in `main`.
- **Body:** the template below, with every section filled. Write “not applicable” with a reason instead of deleting a section.
- **Evidence is mandatory.** Paste the commands you ran and their real results, or link the CI run. A fixture is not proof of a real environment; a test that was not run is listed as pending, never as passed.
- Open it as a **draft** while work is in progress and mark it ready only when the acceptance criteria of the issue are met.
- Keep it small and inside the issue's scope. If the issue turns out to be too big, stop and propose a split on the issue.
- If the change alters a contract, a boundary or a persisted format, say so in *Summary and technical decisions* and point to the architecture decision that records it (a new decision supersedes an old one).
- When changing the OpenAPI contract, run `make generate` and commit the updated client artifacts in the same pull request. Fast CI reports which client is out of date.

## Pull request template

GitHub uses [`.github/pull_request_template.md`](.github/pull_request_template.md). When changing this section, update that file with the same Markdown in the same pull request.

```markdown
Refs #___

<!-- Contribution guide: https://github.com/Buraddomoon/ARGUS/blob/main/CONTRIBUTING.md#opening-a-pull-request -->

## Issue and target

Issue #___ · base: `main` · branch: `<prefix>/<subject>-issue-<n>`

## Summary and technical decisions

What was delivered, which contracts changed and why these choices were made.
Link the architecture decision when one was recorded or superseded.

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
3. After the merge, record on the issue the pull request and the commit SHA in `main`.
4. Close the issue by hand as completed. An issue never closes before its change is in `main`.

## Definition of Done

- [ ] Acceptance criteria demonstrated, with test results on the pull request (or on the issue, for issues that close without one).
- [ ] Documentation, decisions, limitations and relevant sources and licenses checked.
- [ ] Human review accepted and the change verified in `main`.
- [ ] The pull request and the commit SHA in `main` recorded on the issue, which is then closed by hand as completed.

## Writing an issue

- Issues are flat (no parent/child hierarchy). The title is one of `[ARCH]`, `[FEAT]`, `[SEC]`, `[QA]`, `[DESIGN]` or `[DOCS]` followed by an imperative sentence.
- Keep only what is specific to the issue: the observable result, the boundary with neighbor issues, the contract it changes and how it is proven locally (commands and expected results). Use one line of context to point to the delivery. Refer to the pinned map issue for common rules and exclusions and to the [Definition of Done](#definition-of-done) for completion criteria.
- Dependencies are **blocked by** links, and they are mandatory.

The [implementation](.github/ISSUE_TEMPLATE/implementation.md) and [acceptance](.github/ISSUE_TEMPLATE/acceptance.md) templates use the same body. Update both when this section changes. Acceptance issues use `[QA] Accept …` and describe the integrated scenario in the acceptance criteria and test strategy. See [Issues that close without a pull request](#issues-that-close-without-a-pull-request) for the evidence they record.

Copy this body and keep the sections in this order:

```markdown
<!-- Issue standard: https://github.com/Buraddomoon/ARGUS/blob/main/CONTRIBUTING.md#writing-an-issue -->
<!-- Security reporting: https://github.com/Buraddomoon/ARGUS/blob/main/SECURITY.md -->

## Objective

The observable result, in one or two sentences.

## Context

Why the work is needed and how it relates to neighbor issues.

## Dependencies

Blocked by … (also set as native blocked-by links).

## Included scope

## Excluded scope

What belongs to neighbor issues.

## Requirements

The RF-*, RNF-* and ADR-* it implements or respects, and the contract it changes.

## Affected modules

## Deliverables

## Acceptance criteria

- [ ] One verifiable criterion per line.

## Test strategy

The commands and the expected results that prove it locally.

## Definition of Done

- [ ] Follow the [Definition of Done in CONTRIBUTING.md](https://github.com/Buraddomoon/ARGUS/blob/main/CONTRIBUTING.md#definition-of-done).

## Priority

P0, P1 or P2

## Complexity

S, M or L

## Milestone
```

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

## Reporting a security problem

Follow [SECURITY.md](SECURITY.md) to report a vulnerability in ARGUS.
