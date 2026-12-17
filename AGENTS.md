# Agent sessions

[CONTRIBUTING.md](CONTRIBUTING.md) defines the contribution rules for everyone, including the [Git workflow](CONTRIBUTING.md#branches), [pull request process](CONTRIBUTING.md#opening-a-pull-request) and [evidence-only workflow](CONTRIBUTING.md#issues-that-close-without-a-pull-request). The [project map (#1)](https://github.com/Buraddomoon/ARGUS/issues/1) gives the delivery context and shared scope boundaries.

## Session flow

```text
In the repository Buraddomoon/ARGUS, work only on issue #NUMBER.
Read CONTRIBUTING.md, AGENTS.md (when it exists), the map #1, the README
sections and the ADRs cited in the issue. Do not depend on earlier chat history.
Check that every blocking issue is closed.
Create the issue branch from origin/main, deliver only that scope, open the
pull request to main following the template, record the evidence and stop.
For an acceptance issue, record the SHA and the evidence index instead.
```

Use the live issue and repository as session context. Report the pull request or evidence record, the checks performed and any pending validation in the session handoff. Leave integration to the owner as described in [CONTRIBUTING.md](CONTRIBUTING.md#review-merge-and-closing-the-issue).
