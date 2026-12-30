# ARGUS web

The ARGUS web shell uses the [frontend architecture decision](../../docs/architecture/decisions/0020-frontend.md) and the [web design guide](../../docs/product/web.md). The system status page is at `/status`. Its observation time is the time the browser received the most recent readable response from `/health/ready`.

From the repository root, run `pnpm install --frozen-lockfile` and `pnpm --filter @argus/web dev`. Vite forwards REST API and readiness requests to `http://127.0.0.1:8000` by default. Set `ARGUS_DEV_API_URL` to use another local API address. See the [local stack guide](../../infra/README.md) for running the API and opening the Compose-served build.

Run `pnpm --filter @argus/web test` for the component and token tests and `pnpm --filter @argus/web build` for a strict TypeScript check and a production build.

With the production build served by Caddy and core services healthy, run `pnpm --filter @argus/web exec playwright install chromium`, then `ARGUS_WEB_URL=http://127.0.0.1:8080 pnpm --filter @argus/web test:browser`. Use the actual loopback port from the local stack setup. The checks exercise live readiness, keyboard navigation, and computed text and focus contrast in both themes.

## API client

Run `make generate` from the repository root to regenerate `src/api/schema.d.ts` and the CLI models from FastAPI's OpenAPI document. Commit the updated artifacts with contract changes.

Use `src/api/client.ts` for same-origin requests. Supply a session token reader to `createApiClient` when wiring authentication. The client reads it at request time and adds `X-CSRF-Token` to write requests. `ApiError` exposes the HTTP response and parsed Problem Details. Use `formValidationMessages` with a localized validation-code lookup and the field's schema path, such as `["items", 0, "limit"]`.

Use `usePaginatedList` with a resource query key and its sort and filters. Keep the `ETag` response header from the read and pass it to `useEtagMutation` when submitting an edit. On HTTP 412, prompt the user to reload the resource and review the newer version before submitting again.
