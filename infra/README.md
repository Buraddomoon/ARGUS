# Local Compose stack

Run these commands from the repository root with Docker Engine and Docker Compose. Copy `.env.example` to `.env` and set `POSTGRES_PASSWORD` to a local password. `POSTGRES_DB` and `POSTGRES_USER` default to `argus`. Shell environment variables can override values in `.env`. Set `COMPOSE_PROJECT_NAME` to a distinct name if you run multiple checkouts on the same Docker host.

```bash
cp .env.example .env
# Set POSTGRES_PASSWORD in .env before starting.
make up
docker compose --project-directory . -f infra/compose.yml --profile core ps
make down
```

`make up` requires a non-empty `POSTGRES_PASSWORD` from the shell or the root `.env` before running `docker compose --project-directory . -f infra/compose.yml --profile core up -d`. PostgreSQL and Redis should reach `healthy`, with no host ports published. PostgreSQL reads its initialization variables when its data volume is empty. `make down` works without the password and preserves named volumes.

| Profile | Status |
| --- | --- |
| `core` | Runs PostgreSQL and Redis. `web` (Caddy), `api`, `worker` and `cron` are zero-replica placeholders while their application entrypoints are developed. |
| `scan` | Planned. Reserves `runner` on `sandbox`. Scanner execution is tracked in [#112](https://github.com/Buraddomoon/ARGUS/issues/112). |
| `dast` | Planned. The isolated DAST lab is tracked in [#317](https://github.com/Buraddomoon/ARGUS/issues/317). |
| `dev` | Planned. Local notification helpers are tracked in [#257](https://github.com/Buraddomoon/ARGUS/issues/257). |

`edge` contains `web`. `backend` connects `web`, `api`, `worker`, `cron`, `postgres` and `redis`. The internal `sandbox` contains only `redis` and the `runner` placeholder. No service mounts the container engine socket.

`postgres-data` and `redis-data` persist service state. `workspaces` is reserved for the worker and runner to share scan workspaces. `scanner-db` reserves the name for scanner database data that later scanner containers will mount read-only.
