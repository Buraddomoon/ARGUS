# ADR-020: Frontend with React 19, Vite, strict TypeScript, Tailwind 4, shadcn/ui and TanStack

## Status

Accepted

## Date

2026-12-16

## Context

ARGUS needs an authenticated, self-hosted web application with consistent data across screens and shareable filters. The web application uses the same OpenAPI contract as the CLI. [ADR-004](0004-openapi-contract.md)

## Decision

- Build `apps/web` as a single-page application with React 19, Vite 8, and TypeScript in strict mode. Use shadcn/ui components and Tailwind CSS 4 with the [web design tokens](../../product/web.md#visual-identity).
- Use TanStack Router for typed routes and search parameters that represent filters in the URL. Use TanStack Table for tables, Recharts for charts, React Hook Form with Zod for forms and validation, and react-i18next for translations.
- Generate the web API client's types from the shared OpenAPI contract with `openapi-typescript`. TanStack Query owns the query cache, the only global client state. [ADR-004](0004-openapi-contract.md)
- The server reapplies the current viewer's authorization scope on every request. URL filters carry no authorization. The client clears the query cache on HTTP 401 or 403 responses, on session refresh, and when switching users. [ADR-017](0017-authentication.md) · [ADR-018](0018-authorization.md)

## Alternatives considered

- **React Router.** It lacks equivalent typing for URL search parameters.
- **Next.js.** Server-side rendering is unnecessary for an authenticated, self-hosted single-page application.

## Consequences

- A shared query cache keeps data consistent across screens. A shared link restores the filters and shows only the data the current viewer is authorized to see.
- Caddy serves the static Vite build.
- The web authentication delivery verifies that after signing out and signing in as another user, the application shows none of the previous user's cached data.
- The deliveries that cite this decision implement it. Any change to the decision requires a new ADR that supersedes this one.
