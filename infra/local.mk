compose_file := infra/compose.yml
compose := docker compose --project-directory . -f $(compose_file) --profile core

.PHONY: up down compose-ready

up: compose-ready
	$(compose) up -d

down: compose-ready
	$(compose) down

compose-ready:
	@test -f "$(compose_file)" || { echo "The local stack is pending $(compose_file)." >&2; exit 1; }
