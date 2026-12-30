.DEFAULT_GOAL := check

python_sources := apps packages scripts tests

.PHONY: check test fmt install-hooks generate generate-web

check:
	PYTHONPATH=. uv run --locked lint-imports
	uv run --locked ruff check $(python_sources)
	uv run --locked ruff format --check $(python_sources)
	uv run --locked mypy $(python_sources)
	pnpm exec eslint --no-error-on-unmatched-pattern eslint.config.mjs 'apps/web/**/*.{js,mjs,cjs}'
	pnpm exec tsc -p apps/web/tsconfig.json
	pnpm --filter @argus/web test
	pnpm exec prettier --check package.json pnpm-workspace.yaml eslint.config.mjs apps/web
	uv run --locked pytest -m 'not integration and not scanner and not e2e'
	uv run scripts/docs_check.py

test:
	uv run --locked pytest

fmt:
	uv run --locked ruff format $(python_sources)
	pnpm exec prettier --write package.json pnpm-workspace.yaml eslint.config.mjs apps/web

install-hooks:
	pre-commit install --install-hooks

generate:
	uv run --locked python -m scripts.generate_clients

generate-web:
	uv run --locked python -m scripts.generate_clients --web-only

include infra/local.mk
