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

## Visual identity

Dark mode by default (light optional), Inter / IBM Plex Sans and JetBrains Mono, subtle motion, no “hacker” aesthetic. Contrast follows WCAG 2.2 AA (success criteria 1.4.3 and 1.4.11): normal text needs 4.5:1, large text and indicators 3:1. Each color therefore has a **fill** value (badges, buttons, charts) and a **text** value (links and colored text on `bg` or `surface`). Ratios were computed with the WCAG relative-luminance formula; the light theme follows the same rule.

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
