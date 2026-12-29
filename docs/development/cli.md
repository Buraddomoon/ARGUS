# CLI design

This guide describes the target command-line interface for ARGUS. See the [REST API v1 parity table](../api/rest-v1.md#web-and-cli-parity) for how CLI operations map to the web app.

## Installation and profiles

From a workspace checkout, run the available commands with uv.

```sh
uv run --locked argus version
uv run --locked argus status --output json
```

The planned standalone installation uses local wheels until the package is published.

```sh
make cli-wheels
uv tool install dist/argus_cli-*.whl --find-links dist/
```

The installed command is `argus`. Distribution targets include `uv tool` and `pipx`, and a container image for CI. Linux and macOS are supported, with best-effort support for Windows in connected mode.

Profiles live in `~/.config/argus/config.toml`. For `status`, the server is selected in this order.

1. The command's `--profile`, then the global `--profile`. An unknown explicit profile is a usage error.
2. `ARGUS_SERVER`, a direct server URL.
3. `ARGUS_PROFILE`, a named profile in the configuration file.
4. The `default` profile. With no configuration file, it uses `http://127.0.0.1:8080`.

DNS names may end in a single dot, as in `http://argus.example.`. Each hostname label must be nonempty.

```toml
[profiles.default]
server = "https://argus.local"
```

To connect to a local Compose stack from the host, [publish Caddy on loopback](../../infra/README.md#open-the-web-application). The CLI queries `/health/ready` through Caddy.

The system keyring stores the token. If no keyring is available, ARGUS warns and falls back to a file with permissions `0600`. `ARGUS_TOKEN` is used in CI and is never printed.

## Modes

| Mode | Needs a server | Behavior |
|---|---|---|
| Connected | Yes | Uses the same API as the web app for operational flows, including assets, findings, triage, remediation, reports, and user and token administration. |
| Local scan (`argus scan`) | No | Runs the same scanner adapters locally, prints `table` or `json` results and writes SARIF documents, with CycloneDX support arriving with Syft. `--fail-on` evaluates severity or KEV locally. Results are provisional and can be uploaded to a server. `ContainerExecutor` is the default. `NativeExecutor` is limited to local mode, runs tools installed on the machine without the container sandbox on a best-effort basis and is declared in the coverage. |
| CI gate (`argus ci`) | Yes | Scans like `argus scan`, always uploads with a service token and evaluates new findings against the server risk policy (P0–P4). If the server is missing or unreachable, `argus ci` exits with code 5. |
| Terminal dashboard (`argus tui`) | Yes | Uses Textual to browse the overview and triage findings with the keyboard. |

`argus scan` analyzes the working tree, including uncommitted changes. It records the commit and, when the tree is dirty, `dirty: true` and the number of modified paths. The server records this coverage as *working tree* even when a commit is recorded.

## Command tree

```text
argus
├── login | logout | whoami | status | version | completion
├── scan [PATH] [--scanners semgrep,osv,gitleaks,trivy-fs,syft] [--engine container|native]
│       [--output table|json] [--format sarif|cyclonedx --out FILE] [--fail-on critical|high|medium|low|kev]
│       [--baseline FILE] [--upload --project NAME] [--enrich]
├── ci  [PATH] --project NAME [--fail-on P0..P4] [--baseline REF] [--wait SECONDS]
│       [--format sarif --out FILE]  (server policy; always uploads; needs a server)
├── assets       list | show [--owners|--history] | create | update | identifiers | relations | review
├── projects     list | show | create | update | repos add|list
│                config show|set | rules upload
├── scans        run | list | show | logs [--follow] | cancel
│                compare A B [--fail-on-new N]
├── imports      upload FILE [--input-format auto|trivy|openvas|sarif|cyclonedx|csv|json] [--map map.yml]
│                list | show | errors | continue ID --input-format FORMAT
├── findings     list | show
│                triage | assign | comment | history
│                correlations
├── risk         explain FINDING | policy show|validate|simulate|activate | override
├── remediations list | show | create | assign | status | evidence add
│                verify
├── sla          status | overdue
├── exceptions   request | approve | reject | revoke | list | history
│                false-positive
├── intel        status | sync kev|epss|nvd|osv | cve show CVE-ID | cache pull
├── sbom         generate PATH|IMAGE | import FILE | diff A B | export [--format cyclonedx]
├── dast         targets list|create | run TARGET
├── reports      generate --type technical|executive --format html|json|csv|pdf
│                list | download | schedule create|list|disable
├── analytics    summary | series
├── automations  list | show | run
├── admin        users | tokens | audit
└── tui
```

`--fail-on kev` and `--enrich` read a local KEV/EPSS cache filled by `argus intel cache pull`. `--format cyclonedx` arrives with Syft.

## Outputs

| Option | Purpose |
|---|---|
| Global `--output table\|json\|csv` | Selects the presentation of the command result. A TTY defaults to Rich tables. Outside a TTY or with `--output json`, the CLI emits stable versioned JSON with `"schema": "argus.cli/v1"`. The `data` field carries the same content as the API response. The envelope (schema, pagination, warnings) belongs to the CLI. `--output csv` uses CSV-injection protection. |
| `--format` | Available only on commands that write a document (`scan`, `ci`, `reports generate` and `sbom export`). It selects the format of the document written to stdout or to `--out FILE`. |
| `--input-format` | Identifies the format of an input file, as in `imports upload`. |

Using `--output` and `--format` together requires `--out FILE`. The document goes to that file and the result summary goes to stdout. Without `--out FILE` this combination is a usage error (exit code 2).

Within `argus.cli/v1`, exit codes and table columns change only with a deprecation note in the [CHANGELOG](../../CHANGELOG.md), as specified by [ADR-021](../architecture/decisions/README.md#adr-021).

The baseline `version` and `status` commands support `table`, `json`, and `--no-color`/`NO_COLOR`. The `--quiet` option is planned for a later delivery. The version table uses `Name` and `Version`. The status table uses `Component` and `Status`, and displays `unreadable` for any non-text state. JSON includes `pagination: null` and an empty `warnings` list for both commands.

When the API returns Problem Details, `status` prints the title, detail and request ID on stderr with control characters removed. With an HTTP 503 health report, it also displays the component health and exits with code 5. If there is no usable health report, it prints an error on stderr.

## Exit codes

| Exit code | Meaning |
|---|---|
| 0 | Success; gate passed |
| 1 | Gate failed (findings above the threshold) |
| 2 | Invalid usage or arguments |
| 3 | Scanner failure or partial scan with `--strict` |
| 4 | Authentication or authorization |
| 5 | Server unavailable, network error or unusable server response (`argus ci` never passes without its server) |
| 6 | Invalid input, including an invalid or inaccessible CLI configuration |
| 7 | Pending: the server did not finish the evaluation within the wait time (`argus ci`); never a pass |
| 8 | Partial: a bulk operation applied some items and refused others; per-item results are printed |
| 70 | Unexpected CLI error. The CLI prints a diagnostic on stderr. |

## Results bundle

`argus scan --upload` sends a `manifest.json` with the bundle format version, CLI version, commit, dirty flag, tools, versions, configuration and hashes. It also sends each scanner's raw output with secret values removed. Gitleaks runs with `--redact` and the bundle builder masks any remaining secret before writing the bundle. Secret values stay on the machine, so the server cannot compute their instance HMAC. See [minimization in the data model](../architecture/data-model.md).

The server checks the hashes, records the declared provenance as *client-reported*, and revalidates and renormalizes the results using its own parsers. CLI normalization is used only for local display. The server accepts the current bundle format and the previous one. For any other version it returns the [unsupported bundle format error](../api/rest-v1.md#problem-unsupported-bundle-format) in Problem Details, naming the supported versions.

## CI example

This workflow step shows the target usage of the server-backed gate.

```yaml
- run: argus ci . --project shop-web --fail-on P1 --baseline branch:main --format sarif --out argus.sarif
  env:
    ARGUS_SERVER: ${{ vars.ARGUS_SERVER }}
    ARGUS_TOKEN: ${{ secrets.ARGUS_TOKEN }}
```
