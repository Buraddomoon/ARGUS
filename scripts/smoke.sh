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

# Compose runs without terminal input, including when GNU timeout gives it a
# separate process group. Output stays attached to the caller's terminal.
exec </dev/null
bounded=("$timeout_command" --kill-after=5s)

project="argus-smoke-$$-$RANDOM-$RANDOM"
export COMPOSE_PROJECT_NAME="$project" COMPOSE_PROFILES=
export POSTGRES_DB=argus POSTGRES_USER=argus
export POSTGRES_PASSWORD="$RANDOM-$RANDOM-$RANDOM-$RANDOM-$RANDOM-$RANDOM"
export ARGUS_DATABASE_URL= ARGUS_REDIS_URL= ARGUS_WEB_ORIGIN=

compose=(docker compose --ansi never --project-directory . --env-file .env.example
    -f infra/compose.yml -f infra/compose.smoke.yml --profile core -p "$project")

compose_pid=
starting_compose=0
interrupted=0

interrupt() {
    interrupted=$1
    if (( starting_compose )); then
        return
    fi

    trap '' INT TERM
    if [[ -n $compose_pid ]]; then
        # GNU timeout forwards TERM to Compose and enforces the kill-after limit.
        kill -TERM "$compose_pid" 2>/dev/null || true
        wait "$compose_pid" || true
    fi
    echo "Smoke interrupted (exit $interrupted)." >&2
    exit "$interrupted"
}

run_compose() {
    local limit=$1 result=0
    shift

    # Waiting for an asynchronous command lets Bash handle INT and TERM promptly.
    starting_compose=1
    "${bounded[@]}" "$limit" "${compose[@]}" "$@" &
    compose_pid=$!
    starting_compose=0
    if (( interrupted )); then
        interrupt "$interrupted"
    fi
    wait "$compose_pid" || result=$?
    compose_pid=
    return "$result"
}

cleanup() {
    local result=$? image
    trap - EXIT
    trap ':' INT TERM
    if (( result != 0 )); then
        echo "Smoke failed in $project. Core service states and recent logs:" >&2
        "${bounded[@]}" 10s "${compose[@]}" ps --all >&2 || true
        "${bounded[@]}" 10s "${compose[@]}" logs --tail 50 >&2 || true
        # A liveness check can pass when the API reports a failed dependency.
        "${bounded[@]}" 10s "${compose[@]}" exec -T api python -c '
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

    if ! "${bounded[@]}" 60s "${compose[@]}" down --volumes --remove-orphans; then
        echo "Smoke teardown failed for $project." >&2
        if (( result == 0 )); then
            result=1
        fi
    fi
    for image in "$project-api" "$project-web" "$project-smoke"; do
        if "${bounded[@]}" 10s docker image inspect "$image" >/dev/null 2>&1 &&
            ! "${bounded[@]}" 10s docker image rm "$image"; then
            if (( result == 0 )); then
                result=1
            fi
        fi
    done
    if (( result == 0 )); then
        echo "Smoke passed and $project was torn down."
    fi
    exit "$result"
}

trap cleanup EXIT
trap 'interrupt 130' INT
trap 'interrupt 143' TERM

echo "Preparing disposable core stack: $project"
run_compose 0s pull --policy missing postgres redis
run_compose 0s build api web smoke

echo "Waiting up to ${deadline}s for core readiness."
started=$SECONDS
if run_compose "${deadline}s" up \
    --no-build --pull never --wait --wait-timeout "$deadline"; then
    echo "Core ready in $((SECONDS - started))s."
else
    echo "Core startup failed after $((SECONDS - started))s (readiness limit: ${deadline}s)." >&2
    exit 1
fi

echo 'migrate: checking the current database revision against Alembic head'
if ! run_compose 15s exec -T api python -m argus_server.database.migrate --check-heads; then
    echo 'migrate: database revision check failed.' >&2
    exit 1
fi

echo 'CLI: argus status through Caddy'
run_compose 60s run --rm --no-deps -T smoke argus status --output json
echo 'Web: live status through Caddy in Chromium'
run_compose 120s run --rm --no-deps -T smoke \
    node node_modules/@playwright/test/cli.js test status.smoke.ts --reporter=line

services=$("${bounded[@]}" 10s "${compose[@]}" config --services)
states=$("${bounded[@]}" 10s "${compose[@]}" ps --all --format '{{.Service}} {{.State}}{{if .Health}}/{{.Health}}{{end}}')
while IFS= read -r service; do
    # Compose --wait already checked that this one-shot service exited successfully.
    if [[ $service == migrate ]]; then
        continue
    fi
    if ! grep -Fxq -e "$service running" -e "$service running/healthy" <<< "$states"; then
        echo "Core service $service is missing, stopped or unhealthy." >&2
        exit 1
    fi
done <<< "$services"
