#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."

deadline=180
timeout_command=timeout
if ! command -v "$timeout_command" >/dev/null; then
    timeout_command=gtimeout
fi
if ! command -v "$timeout_command" >/dev/null; then
    echo 'Smoke requires GNU timeout (timeout or gtimeout).' >&2
    exit 1
fi

project="argus-smoke-$$-$RANDOM-$RANDOM"
export COMPOSE_PROJECT_NAME="$project" COMPOSE_PROFILES=
export POSTGRES_DB=argus POSTGRES_USER=argus POSTGRES_PASSWORD="$project"
export ARGUS_DATABASE_URL= ARGUS_REDIS_URL= ARGUS_WEB_ORIGIN=

compose=(docker compose --ansi never --project-directory . --env-file .env.example
    -f infra/compose.yml -f infra/compose.smoke.yml --profile core -p "$project")

cleanup() {
    local result=$? image
    trap - EXIT
    if (( result != 0 )); then
        echo "Smoke failed in $project. Core service states and recent logs:" >&2
        "$timeout_command" 10s "${compose[@]}" ps --all >&2 || true
        "$timeout_command" 10s "${compose[@]}" logs --tail 50 >&2 || true
        # A liveness check can pass when the API reports a failed dependency.
        "$timeout_command" 10s "${compose[@]}" exec -T api python -c '
from urllib.error import HTTPError
from urllib.request import urlopen

try:
    response = urlopen("http://127.0.0.1:8000/health/ready", timeout=5)
except HTTPError as error:
    response = error
with response:
    print(f"API readiness (HTTP {response.status}): {response.read().decode()}")
' >&2 || true
    fi

    if ! "${compose[@]}" down --volumes --remove-orphans; then
        echo "Smoke teardown failed for $project." >&2
        result=1
    fi
    for image in "$project-api" "$project-web" "$project-smoke"; do
        if docker image inspect "$image" >/dev/null 2>&1 && ! docker image rm "$image"; then
            result=1
        fi
    done
    if (( result == 0 )); then
        echo "Smoke passed and $project was torn down."
    fi
    exit "$result"
}

trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

echo "Preparing disposable core stack: $project"
"${compose[@]}" pull --policy missing postgres redis
"${compose[@]}" build api web smoke

echo "Waiting up to ${deadline}s for core readiness."
started=$SECONDS
if "$timeout_command" --kill-after=5s "${deadline}s" "${compose[@]}" up \
    --no-build --pull never --wait --wait-timeout "$deadline"; then
    echo "Core ready in $((SECONDS - started))s."
else
    echo "Core startup failed after $((SECONDS - started))s (readiness limit: ${deadline}s)." >&2
    exit 1
fi

echo 'CLI: argus status through Caddy'
"${compose[@]}" run --rm --no-deps -T smoke argus status --output json
echo 'Web: live status through Caddy in Chromium'
"${compose[@]}" run --rm --no-deps -T smoke \
    node node_modules/@playwright/test/cli.js test status.smoke.ts --reporter=line

services=$("${compose[@]}" config --services)
states=$("${compose[@]}" ps --all --format '{{.Service}} {{.State}}{{if .Health}}/{{.Health}}{{end}}')
while IFS= read -r service; do
    if ! grep -Fxq -e "$service running" -e "$service running/healthy" <<< "$states"; then
        echo "Core service $service is missing, stopped or unhealthy." >&2
        exit 1
    fi
done <<< "$services"
