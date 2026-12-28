# ADR-022: Reports with autoescaped Jinja2, PDF with WeasyPrint and protected CSV

## Status

Accepted

## Date

2026-12-16

## Context

ARGUS needs technical and executive reports in HTML, JSON, and CSV, with PDF to follow. Reports need to be shareable without exposing secrets or full source code. [Functional requirements (RF-RPT)](../../product/requirements.md) · [ADR-019](0019-secrets-handling.md)

## Decision

- Build a shared report data model on the server. Exclude secrets and full source code from the model. Every format includes the scope, sources, generation date, and limitations.
- Render HTML with Jinja2 autoescape enabled and embedded CSS so the report can open offline. Use that same HTML for on-screen viewing and PDF rendering. Render PDF with WeasyPrint and a `url_fetcher` that blocks external resources. Use server-generated SVG for PDF charts.
- Use a versioned schema for JSON reports. Include a fixed limitations section in HTML, PDF, and JSON.
- Neutralize spreadsheet formulas in all CSV exports through the shared CSV writer. For report CSV, prepend `#` comment lines for scope, sources, generation date, and limitations. Keep the header row even when there are no data rows. Ordinary tabular exports, including the CLI's `--output csv` and audit export, use the shared writer to emit plain CSV with one header row. [Security requirements](../../product/non-functional-requirements.md#non-functional-requirements) · [ADR-021](0021-cli.md)

## Alternatives considered

**Headless Chrome for PDF.** A full browser is heavier to run and has a larger attack surface.

## Consequences

- The screen and PDF share a template. Styling and chart assets must be available to the renderer without external fetches.
- Consumers of report CSV need to skip the leading comment lines before reading the header. Consumers of ordinary tabular exports can read the header on the first line.
- The deliveries that cite this decision implement it. Changing the decision requires a new ADR that supersedes this one.
