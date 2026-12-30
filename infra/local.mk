compose_file := infra/compose.yml
compose := docker compose --project-directory . -f $(compose_file) --profile core

.PHONY: up down compose-ready smoke

# Use Compose's environment resolution while requiring a password only for startup.
up: compose-ready
	@printf '%s\n' 'x-required-postgres-password: "$${POSTGRES_PASSWORD:?Set POSTGRES_PASSWORD in .env or export it in your shell.}"' | \
		$(compose) -f - config --quiet
	@$(compose) up -d --wait || { result=$$?; $(compose) logs --tail 50 migrate >&2; exit $$result; }

down: compose-ready
	$(compose) down

smoke: compose-ready
	./scripts/smoke.sh

compose-ready:
	@test -f "$(compose_file)" || { echo "The local stack is pending $(compose_file)." >&2; exit 1; }
