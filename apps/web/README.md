# ARGUS web

The ARGUS web shell uses the [frontend architecture decision](../../docs/architecture/decisions/0020-frontend.md) and the [web design guide](../../docs/product/web.md). The system status page is at `/status`. Its observation time is the time the browser received the most recent readable response from `/health/ready`.

From the repository root, run `pnpm install --frozen-lockfile` and `pnpm --filter @argus/web dev`. Vite forwards readiness requests to `http://127.0.0.1:8000` by default. Set `ARGUS_DEV_API_URL` to use another local API address. See the [local stack guide](../../infra/README.md) for running the API and opening the Compose-served build.

Run `pnpm --filter @argus/web test` for the component and token tests and `pnpm --filter @argus/web build` for a strict TypeScript check and a production build.

With the production build served by Caddy and core services healthy, run `pnpm --filter @argus/web exec playwright install chromium`, then `ARGUS_WEB_URL=http://127.0.0.1:8080 pnpm --filter @argus/web test:browser`. Use the actual loopback port from the local stack setup. The checks exercise live readiness, keyboard navigation, and computed text and focus contrast in both themes.
