# Local Compose stack

Run these commands from the repository root with Docker Engine and Docker Compose. Copy `.env.example` to `.env` and set `POSTGRES_PASSWORD` to a local password. `POSTGRES_DB` and `POSTGRES_USER` default to `argus`. Shell environment variables can override values in `.env`. Set `COMPOSE_PROJECT_NAME` to a distinct name if you run multiple checkouts on the same Docker host.

```bash
cp .env.example .env
# Set POSTGRES_PASSWORD in .env before starting.
make up
docker compose --project-directory . -f infra/compose.yml --profile core ps
make down
```

`make up` requires a non-empty `POSTGRES_PASSWORD` from the shell or the root `.env`. Caddy, the API, PostgreSQL and Redis should reach `healthy`, and the RQ worker and cron should be running. The stack publishes no host ports. PostgreSQL reads its initialization variables when its data volume is empty. `make down` works without the password and preserves named volumes.

The `migrate` service waits for healthy PostgreSQL and runs Alembic's `upgrade head` using the server image and its database settings. It exits successfully once the current database is at head. The API, worker and cron start after that exit. Later starts apply only pending revisions on the existing volume. If the migration fails, `make up` reports the `migrate` service and prints its recent logs with credentials redacted. Use the following command to inspect the revision after startup.

```bash
docker compose --project-directory . -f infra/compose.yml --profile core \
    exec -T api python -m argus_server.database.migrate --check-heads
```

| Profile | Status |
| --- | --- |
| `core` | Runs `web` (Caddy), `api`, `worker`, `cron`, PostgreSQL and Redis, with `migrate` as a one-shot startup service. |
| `scan` | Reserves `runner` on `sandbox` for scanner execution. |
| `dast` | Reserves a profile for the isolated DAST lab. |
| `dev` | Reserves a profile for local notification helpers. |

`edge` contains `web`. `backend` connects `web`, `api`, `worker`, `cron`, `migrate`, `postgres` and `redis`. The internal `sandbox` contains only `redis` and the `runner` placeholder. No service mounts the container engine socket.

`postgres-data` and `redis-data` persist service state. `workspaces` is reserved for the worker and runner to share scan workspaces. `scanner-db` reserves the name for scanner database data that later scanner containers will mount read-only.

## Run the smoke test

Run `make smoke` from the repository root with Docker Engine and Compose, Bash, Make, and GNU `timeout` (`gtimeout` also works). The first run downloads the pinned images and workspace dependencies. The script supplies its own Compose configuration and runs the CLI and browser in a container.

After image preparation, the `core` stack has 180 seconds to become ready, including the `migrate` step. The test checks the running stack's database revision against Alembic head before the CLI and headless Chromium check the live API through Caddy. Failures print service names, recent logs, and the API readiness report when available. Each run tears down its own containers, networks and volumes, so `make smoke && make smoke` starts with fresh volumes both times.

## Open the web application

Compose builds the Vite application and serves it through Caddy at `http://web:8080` on `edge`. For browser access from the host, add a local Compose override that binds only Caddy to loopback:

```yaml
services:
  web:
    ports:
      - "127.0.0.1:8080:8080"
```

With that override saved outside the repository, pass it to Compose after `infra/compose.yml` using a second `-f` flag. Open `http://127.0.0.1:8080/status` to view live readiness. Use the same override when stopping the stack.

## API health and metrics

Caddy serves HTTP within `edge` at `http://web:8080` and proxies `/api/*` and `/health/*` to the API. `/health/live` returns `200` while the API is serving. `/health/ready` checks PostgreSQL, Redis and the `argus:worker:heartbeat` Redis key. The worker refreshes the key every 10 seconds while idle or monitoring a job. With no active worker, the key expires within 30 seconds of the last refresh and readiness returns `503` with the worker `down`. Optional components report `disabled` without affecting readiness. `/api/v1/meta` reports the API and server versions and the results-bundle format version for this API contract.

Scrape Prometheus at `http://api:8000/metrics` from `backend`. Caddy returns `404` for `/metrics` on `edge`. The API exports request counts and latency with route templates as labels. `argus_queue_wait_seconds{queue="…"}` measures how long the job at the front of each worker queue has been waiting and is zero for an empty queue. Queue wait is informational and does not affect readiness.

Compose uses the PostgreSQL initialization settings to connect to `postgres`. The API, worker and cron share `ARGUS_REDIS_URL`, which defaults to `redis://redis:6379/0`. Set `ARGUS_DATABASE_URL` or `ARGUS_REDIS_URL` to override those connections. `ARGUS_WEB_ORIGIN` optionally grants CORS access to one exact origin for a separately served web client.

For paginated routes, generate a key with `openssl rand -hex 32` and set `ARGUS_CURSOR_SIGNING_KEY` in the shell or the untracked `.env`. Use the same key for all API replicas. Requests to paginated routes return `503` until the key is configured.

The default Caddy listener uses HTTP inside the Compose networks. To add a TLS listener, mount a Caddy site file under `/etc/caddy/sites/` with a `.caddy` extension and use `import argus_api` inside its site block. The shared configuration sets HSTS when Caddy terminates TLS and removes it from plain HTTP responses. It bases this decision on the connection to Caddy. The standalone API sets HSTS when it serves HTTPS directly.

For a server run outside Compose, export the API settings before launching `uv run --locked uvicorn argus_server.app:create_app --factory --no-access-log`. Set `ARGUS_SECRETS_DIR` to a directory with files named after their variables, such as `ARGUS_DATABASE_URL` or `ARGUS_POSTGRES_PASSWORD`, to load API secrets from files. Environment variables take precedence over those files. Compose reads the root `.env` for interpolation.

Run the integration check with `ARGUS_TEST_API_COMPOSE=1 uv run --locked pytest -m integration -s tests/integration/test_api_edge.py`. It builds a disposable project, verifies routes and HSTS through Caddy, and exercises RQ job execution, cron scheduling, and worker readiness through job processing, shutdown and recovery.
