# Web information architecture and visual identity

## Navigation

| Group | Pages |
|---|---|
| Overview | Overview |
| Inventory | Assets · Projects |
| Analysis | Scans · Imports · DAST Lab |
| Findings | Findings · Dependencies · Secrets · SBOM |
| Risk | Prioritization · Intelligence (CVE, KEV, EPSS, sources) |
| Management | Remediation · SLA · Exceptions |
| Reports | Reports · Analytics |
| Administration | Integrations · Automations · Notifications · Settings (users, roles, tokens, organization, policies, retention, audit) |

## Interaction patterns

- TanStack tables with cursor pagination, configurable columns, filters and sorting reflected in the URL (shareable links).
- Empty, loading and error states on every screen; no made-up numbers; a permanent **DEMO** banner when data is demonstration data.
- Missing data shown as “unknown”, “unavailable” or “not applicable” (the three states of `RF-RSK-03`) with a tooltip that explains which, never as zero.
- Destructive or sensitive actions require confirmation and a justification; no decorative button without a function.
- Code snippets with line numbers, line highlighting and masked secrets; scanner text always rendered as plain text.
- A “Why this priority?” panel on every finding.

## Language

Brazilian Portuguese by default, English completed before v1.0 (react-i18next).

## Screen content and states

The tables cover the sidebar pages and their supporting views. Each row gives the minimum visible blocks and the inputs they need. Lists, details and actions use the signed-in user's scope and permissions. [Roles](scope.md#roles) and [REST API resources](../api/rest-v1.md#resources)

### Missing values and screen states

The missing-value labels are localized. Each label has a tooltip explaining why the field has that state. Show a measured zero as `0`. [RF-RSK-03](requirements.md)

| Data state | Display | Meaning |
|---|---|---|
| `unknown` | Unknown | The field applies and its value has yet to be established. |
| `unavailable` | Unavailable | The field applies and its value cannot currently be obtained. If a last valid value exists, show its date and the source status. |
| `not_applicable` | Not applicable | The field does not apply to this record or operation. |

An empty state follows a successful read with no records in the current scope or selection. While a block loads, keep its label visible and mark it as loading. In a partial state, keep useful results visible and identify the missing, stale, or incomplete blocks. If a required read or action fails, explain the affected operation and offer a retry when available. The missing-value labels apply to individual fields in all of these states. [RNF-UX-04](non-functional-requirements.md)

### Overview

| Screen | Minimum content | Data needed | Missing values | Empty | Loading | Partial | Error |
|---|---|---|---|---|---|---|---|
| Overview | Inventory and monitoring totals, recent scans, open and critical findings, KEV, pending work, overdue SLA, priority distribution and trends, top priorities, source and scanner status | Scoped asset and project counts, execution summaries, finding and SLA totals, risk and coverage snapshots, source and scanner health with timestamps | Unavailable source health or trend data carries the affected source or period | No inventory or assessment history yet | Load summary blocks and recent activity | Keep available cards and flag stale sources or coverage gaps in trends | Name the summary or health block that failed |

### Inventory

| Screen | Minimum content | Data needed | Missing values | Empty | Loading | Partial | Error |
|---|---|---|---|---|---|---|---|
| Assets and identity review | Asset list with type, unit, criticality and monitoring status, plus the identity review queue | Scoped asset summaries and identifiers, open identity review items and candidate matches | Unknown criticality or unresolved asset identity | No assets, matching results, or review items, as appropriate | Load asset rows and review queue | Keep inventory visible if the review queue fails to load | Explain the failed list read or review action |
| Asset detail | Identity, context, relationships, observations and the explained internal risk indicator | Asset identifiers and relationships, ownership and context, observations, scoped risk aggregates and their inputs | Unknown exposure, unavailable observation source | No relationships or observations for this asset | Load identity and detail blocks | Keep identity visible while marking missing observation or risk data | Report an asset that cannot be opened or name the failed block |
| Projects | Project list with linked repositories and recent analysis status | Scoped projects, repository summaries and latest execution states | Unavailable repository details when the connection is down | No projects or matching results | Load project rows | Keep project rows if scan status is delayed | Explain the project-list failure |
| Project detail | Repositories, analysis configuration, history by commit and the explained internal risk indicator | Repository configuration, revisions and execution history, policies and scoped risk aggregates | Unknown revision on an associated result, unavailable repository metadata | No repositories or analysis history for this project | Load project details and history | Keep configuration visible if history or risk data is missing | Identify the project read or configuration action that failed |

### Analysis

| Screen | Minimum content | Data needed | Missing values | Empty | Loading | Partial | Error |
|---|---|---|---|---|---|---|---|
| Scans | Execution list and authorized run and cancel actions, with target, revision, tools and status | Scoped execution summaries, authorized targets, scanner options and current states | Unknown revision if one applies, not applicable where the target has no revision | No executions or matching results | Load the execution list and available scanners | Keep available runs while marking unavailable scanner status | Identify the failed list, run or cancel request |
| Scan detail | Progress, tool outcomes, logs, coverage, results and any CI gate decision | Job and tool status, redacted logs, scope, versions, coverage, finding links and gate result | Unavailable tool logs, not applicable gate if none was requested | No logs or results have arrived for the run | Load execution status and output | Show completed tools and mark incomplete or failed coverage | Distinguish a failed request from a recorded failed scan |
| Execution comparison | New, resolved, persistent and inconclusive findings, coverage comparison and evolution by commit | Two selected scans or imports, revisions, normalized result sets, coverage and comparison outcome | Not applicable commit for an import with no revision, unavailable coverage when it cannot be retrieved | Select two executions, or show that the comparison returned no differences | Load both executions and the comparison | Keep comparable results visible and mark coverage gaps as inconclusive | Identify the execution or comparison that failed |
| Imports | Upload and history, with source, format, status and record counts | Supported formats, scoped import jobs, source and processing summaries | Unknown format before detection, unavailable counts if processing results cannot be read | No imports or matching results | Load import history | Keep known status and identify counts still pending | Explain upload or history failure |
| Import preview and mapping | Format, preview, field mappings, templates and validation feedback | Detected format, preview rows and headers, mapping templates and validation results | Unknown detected format, not applicable mapping for a format requiring none | Select a report, or show that the parsed preview has no rows | Load preview and templates | Show parsed rows with per-row validation issues | Explain a failed parse, template read or submission |
| Import detail | Processing status, asset resolution, successful records and per-record errors | Import job, record outcomes, counts, asset matches and linked findings | Unknown asset assignment pending review, unavailable details for an unreadable record | No records yet, or no errors when processing succeeded | Load status and record results | Show successful records alongside failures and unresolved assets | Identify the failed request or failed processing job |
| DAST Lab targets | Lab targets, authorization status and expiry, and the authorized baseline run action | Scoped target records, the environment and scope, authorizing owner, expiry and permissions | Unavailable authorization status disables the run action | No authorized lab target in scope | Load targets and authorization | Keep listed targets visible and mark authorization that could not be checked | Identify the target read or run request that failed |
| DAST Lab runs | Run status, alerts with evidence and activity log | Authorized target reference, run status, normalized alerts, evidence and audit events | Unavailable tool output or evidence | No runs, or no alerts on a completed run | Load run status and output | Keep confirmed alerts and mark incomplete coverage | Distinguish a failed request from a recorded failed run |

### Findings

| Screen | Minimum content | Data needed | Missing values | Empty | Loading | Partial | Error |
|---|---|---|---|---|---|---|---|
| Findings | Filterable results with asset, type, severity, priority, state, owner and due date, plus authorized triage and bulk actions | Scoped findings, current assessments, assignments, SLA clocks and permissions | Unknown severity when undetermined, unavailable enrichment when a source is down, not applicable SLA where no clock applies | No findings or no matches for the current filters | Load result rows | Keep finding rows and mark unavailable assessment or SLA data | Explain the failed query or action |
| Finding detail | Finding context, original and normalized severity, evidence, sources, “Why this priority?”, triage, timeline and fix verification | Finding and observations, location and redacted snippets, assessment factors and policy version, linked remediations, verification outcomes and history | Unknown risk inputs, unavailable source evidence, not applicable CVSS for a SAST finding without an associated vulnerability | No comments, verification, or linked remediation yet, by block | Load finding and evidence blocks | Keep evidence and history visible, flag assessment or coverage gaps | Identify the failed finding read or action |
| Dependencies | Package inventory, affected findings and reported fixes | Manifest or component identifiers, dependency relationships, versions, advisories and fixed versions with sources | Unknown installed version, unavailable advisory details | No dependencies in the selected scope | Load packages and advisory summaries | Show packages and mark advisory gaps | Explain the failed package or advisory read |
| Secrets | Redacted findings with location, rule, status and history | Masked evidence, scanner rule, location, finding state and timestamps | Unknown location if absent from source, unavailable redacted evidence if the source cannot be read | No secret findings in scope | Load masked findings | Keep available rows and identify missing redacted evidence | Explain the failed read without exposing secret material |
| SBOM | SBOM history, component inventory and generate, import, compare and export actions | SBOM source, linked project or asset and revision, component PURL, version, license, origin and direct/transitive relation, comparison results | Unknown license, unavailable comparison data, not applicable commit for an SBOM without a repository revision | No SBOMs or no components in the selected SBOM | Load list, components or comparison | Show available components and flag missing metadata or comparison inputs | Identify the failed SBOM action or read |

### Risk

| Screen | Minimum content | Data needed | Missing values | Empty | Loading | Partial | Error |
|---|---|---|---|---|---|---|---|
| Prioritization | Ranked findings, contextual versus CVSS-only priority, explanations and override history | Scoped assessments, policy version, CVSS metrics, factor inputs and gaps, override actor and reason | Unknown factor, unavailable provider or assessment, not applicable CVSS-only comparison without applicable CVSS | No assessments or no matches | Load ranked results and explanations | Mark pending reassessments and show data gaps alongside available assessments | Identify the failed query or override |
| Intelligence sources | Source status, freshness, history and manual sync for authorized users | Provider sync status, last valid retrieval, timestamps, source errors and permissions | Unavailable source shows whether a dated snapshot exists | No sync history for configured sources | Load source status and history | Keep dated data visible when a source fails | Name the source or sync request that failed |
| CVE search and vulnerability detail | Search, description, references, affected products, CWEs and CVSS metrics grouped by source, with provenance and changes | Catalog records, identifiers and aliases, source records and dates, metric versions and change history | Unknown metric if unreported, unavailable provider if lookup fails, not applicable affected-version fields where the source marks them inapplicable | No matches, or no references or changes for the selected record | Load search or source records | Keep known fields and show gaps or divergent metrics per source | Identify the failed catalog or source read |
| KEV | Catalog membership, date added, reference due date and history | KEV entries, source and snapshot date, recorded changes | Unavailable membership when the feed cannot be read and no valid snapshot exists | No entries or matches in a successfully loaded catalog | Load entries and source freshness | Show last valid dated entries and source status | Explain the catalog failure if no snapshot is usable |
| EPSS | Score, percentile, observation date, model version and history | EPSS records for the selected CVE, model version, dated history and source state | Unknown score if unreported, unavailable source, not applicable EPSS for a finding without a CVE | No score history for the selected CVE | Load score and series | Keep last valid values with dates and flag gaps | Explain the failed EPSS read |

### Management

| Screen | Minimum content | Data needed | Missing values | Empty | Loading | Partial | Error |
|---|---|---|---|---|---|---|---|
| Remediation | Tasks and task detail with linked findings and assets, owner, priority, due date, instructions, state, evidence, comments, history and verification | Scoped tasks, linked records, assignments, SLA clock, evidence, history and verification outcomes | Unknown verification outcome until assessed, unavailable linked evidence, not applicable due date where no SLA applies | No tasks or no evidence for the selected task | Load task rows or detail blocks | Keep task context visible if linked evidence or verification is unavailable | Explain failed read, update or verification |
| SLA | Upcoming and overdue work, escalations, statistics and authorized policy and calendar settings | Scoped clocks, due dates and changes, applied policies, calendar and escalation records, KEV reference date | Unavailable statistics if inputs fail, not applicable SLA where no policy covers the item | No clocks match the selected view, or no policy exists yet | Load clock list, statistics or policies | Keep due dates where available and mark incomplete statistics | Identify the failed read or policy action |
| Exceptions | Risk acceptances and false-positive decisions, scope, rationale, evidence, status, history and expiry | Scoped requests and decisions, linked findings, actor and permission, compensating controls, evidence and expiry | Unavailable evidence, not applicable expiry for a false positive with no expiry by design | No exceptions or matching decisions | Load requests, decisions and history | Keep decision records visible and mark missing supporting data | Explain a failed read or decision action |

### Reports

| Screen | Minimum content | Data needed | Missing values | Empty | Loading | Partial | Error |
|---|---|---|---|---|---|---|---|
| Reports | Technical and executive report generation, status, history, downloads and schedules | Report type, scope and period, job status, artifact metadata, schedules and permissions | Unavailable artifact when retrieval fails, not applicable schedule for a one-off report | No generated reports or schedules | Load history and schedules | Keep completed reports visible with pending or failed items identified | Identify the failed generation, download or schedule request |
| Analytics | Period and scope filters, finding trends, mean and median MTTR, SLA, coverage and period comparison | Dated finding, risk and coverage snapshots, asset dimensions, remediation timings and SLA results | Not applicable MTTR if no fix qualifies, unavailable series for an unserved period | No observations for the selected period and scope | Load indicators and series | Mark gaps in snapshots or coverage and keep supported series | Name the failed indicator or series |

### Administration

| Screen | Minimum content | Data needed | Missing values | Empty | Loading | Partial | Error |
|---|---|---|---|---|---|---|---|
| Integrations | Connections with type, status and last test, configuration and authorized test action | Provider type, scoped connection metadata and test outcomes, credential status without credential values | Unknown health before the first test, unavailable provider when unreachable | No configured connections | Load connection summaries | Keep configuration summaries and mark unavailable connection health | Explain failed read, connection test or configuration request |
| Automations | Routine schedules, next run, run history, status and authorized scheduling or run-now actions | Routine catalog, schedules, queue and job status, last and next run, redacted logs and audit data | Not applicable next run for a disabled schedule, unavailable run logs | No schedules or executions for the selected routine | Load schedules and run history | Keep schedules visible while marking missing history or logs | Explain failed read, schedule change or run request |
| Notifications | Inbox, preferences, rules and delivery status | Scoped notification events, read state, configured channels and preferences, available delivery records | Not applicable external delivery for in-app-only items, unavailable delivery status when it cannot be read | No notifications or rules for the selection | Load inbox and preferences | Keep available messages if preferences or delivery history cannot be loaded | Explain failed read or preference update |
| Settings › Users | User list, account state and assigned roles and units | Scoped user records, memberships and permissions | Unavailable membership data when its read fails | No users match the selection | Load user rows | Keep users visible and mark missing role or unit data | Identify the failed user read or update |
| Settings › Roles | Roles and their permissions and ownership scopes | Role definitions, permissions and applicable scope | Not applicable unit scope for permissions that are not unit-scoped | No roles match the selection | Load role and permission data | Keep role names visible and identify missing permissions or scope | Identify the failed role or permission read |
| Settings › Tokens | Personal and service token metadata, scopes and authorized issuance or revocation | Scoped token metadata, actor or service, scope, expiry and revocation state | Not applicable fields for token types where they do not apply | No tokens in scope | Load token metadata | Keep metadata visible and mark unavailable scope data | Explain failed read, issuance or revocation |
| Settings › Organization | Organization, units and classification scales | Organization settings, unit records, scales and authorized actions | Unavailable scale or unit data for a failed read | No units or scale entries for the selection | Load organization settings | Keep valid settings blocks visible | Identify the failed field group or update |
| Settings › Policies | Risk policy versions, active version, editor, validation, simulation and activation | Policy definitions and versions, validation and simulation results, comparison inputs and permissions | Not applicable simulation result before a simulation, unavailable result if the service cannot return it | No versions for the selected policy | Load policy versions or simulation results | Keep policy and existing results visible with their version and identify missing inputs | Explain failed validation, simulation or activation |
| Settings › Retention | Retention settings and cleanup history | Effective retention policy, resource class and cleanup run summaries | Not applicable cleanup history for a class excluded from cleanup, unavailable history on read failure | No cleanup runs yet | Load policy and run history | Keep policy visible with missing run history identified | Identify the failed read or policy update |
| Settings › Audit | Filtered audit events and authorized export, with actor, action, target and time | Scoped event records, event metadata and export permissions | Not applicable user actor for system events, unavailable optional details if they cannot be read | No events match the filters | Load events | Keep readable events and flag missing details | Identify the failed query or export |

### Supporting screens

| Screen | Minimum content | Data needed | Missing values | Empty | Loading | Partial | Error |
|---|---|---|---|---|---|---|---|
| Sign-in | Sign-in form and MFA challenge when required | Session state, authentication response and challenge state | Not applicable MFA challenge when it is not required | Show the initial form ready for input | Show pending sign-in or verification | When a challenge is required, show it while sign-in is pending | Show the sign-in or verification error without disclosing account details |
| Status | Component health and the latest successful observation time when available | API health response and reported component states | Unavailable component health when it cannot be obtained | No component details in a successful response | Load health status | Show reported components and mark missing results | Explain that live health could not be retrieved |

## Visual identity

Dark mode by default (light optional), Inter / IBM Plex Sans and JetBrains Mono, subtle motion, no “hacker” aesthetic. Contrast follows WCAG 2.2 AA (success criteria 1.4.3 and 1.4.11): normal text needs 4.5:1, large text and indicators 3:1. Each color therefore has a **fill** value (badges, buttons, charts) and a **text** value (links and colored text on `bg` or `surface`). Ratios were computed with the WCAG relative-luminance formula; the light theme follows the same rule.

### Dark theme (default)

| Token | Fill | Text on `bg` / `surface` | Use | Contrast |
|---|---|---|---|---|
| `bg` | `#0B0F14` | — | background | — |
| `surface` | `#121821` | — | cards, tables | — |
| `text` | — | `#E5E7EB` | body text | 15.5 / 14.4 |
| `primary` | `#1E3A8A`, white label | — | navigation, primary actions | white on fill 10.4 |
| `accent` | `#0F766E`, white label | `#2DD4BF` | highlights, links, success | white on fill 5.5 · text 10.3 / 9.6 |
| `muted-accent` | `#6D5BD0`, white label | `#A78BFA` | intelligence, secondary charts | white on fill 5.2 · text 7.1 / 6.5 |
| `critical` | `#DC2626`, white label | `#F87171` | critical severity/priority only | white on fill 4.8 · text 6.9 / 6.4 |
| `high` | `#EA580C`, `#0B0F14` label | `#EA580C` | severity | dark on fill 5.4 · text 5.4 / 5.0 |
| `medium` | `#CA8A04`, `#0B0F14` label | `#CA8A04` | severity | dark on fill 6.5 · text 6.5 / 6.1 |
| `low` | `#2563EB`, white label | `#60A5FA` | severity | white on fill 5.2 · text 7.6 / 7.0 |
| `info` | `#64748B`, white label | `#94A3B8` | severity | white on fill 4.8 · text 7.5 / 7.0 |

Severity is never conveyed by color alone: a label or icon is always present.

### Light theme

The light theme uses the same token roles and label-on-fill pairs. Its text variants are paired with the light background and surface.

| Token | Fill | Text on `bg` / `surface` | Use | Contrast |
|---|---|---|---|---|
| `bg` | `#FFFFFF` | — | background | — |
| `surface` | `#F1F5F9` | — | cards, tables | — |
| `text` | — | `#0F172A` | body text | 17.85 / 16.30 |
| `primary` | `#1E3A8A`, white label | — | navigation, primary actions | white on fill 10.36 |
| `accent` | `#0F766E`, white label | `#0F766E` | highlights, links, success | white on fill 5.47 · text 5.47 / 5.00 |
| `muted-accent` | `#6D5BD0`, white label | `#5B43B3` | intelligence, secondary charts | white on fill 5.18 · text 7.24 / 6.61 |
| `critical` | `#DC2626`, white label | `#B91C1C` | critical severity/priority only | white on fill 4.83 · text 6.47 / 5.91 |
| `high` | `#EA580C`, `#0B0F14` label | `#9A3412` | severity | dark on fill 5.40 · text 7.31 / 6.67 |
| `medium` | `#CA8A04`, `#0B0F14` label | `#854D0E` | severity | dark on fill 6.54 · text 6.85 / 6.25 |
| `low` | `#2563EB`, white label | `#1D4ED8` | severity | white on fill 5.17 · text 6.70 / 6.12 |
| `info` | `#64748B`, white label | `#475569` | severity | white on fill 4.76 · text 7.58 / 6.92 |

### Contrast verification

Both tables list the contrast of the label against its fill and the contrast of the text variant against `bg` then `surface`. White labels use `#FFFFFF`. Compute each ratio from the sRGB relative luminances as `(Llighter + 0.05) / (Ldarker + 0.05)` and use the unrounded ratio when checking thresholds. [WCAG relative luminance](https://www.w3.org/TR/WCAG22/#dfn-relative-luminance)

For an indicator on `bg` or `surface`, use a listed text variant, or the body-text token for `primary`. For an indicator inside a fill, use the listed label color. Where an indicator, chart mark, focus ring or control boundary depends on contrast with other adjacent colors, check those rendered colors at 3:1 or higher. Check normal text at 4.5:1 or higher and large text at 3:1 or higher. [WCAG 1.4.3](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html) · [WCAG 1.4.11](https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html)

For [RNF-UX-02](non-functional-requirements.md), [issue #54](https://github.com/Buraddomoon/ARGUS/issues/54) verifies the theme pairs on rendered components. Its evidence measures the actual foreground and adjacent background in both themes.
