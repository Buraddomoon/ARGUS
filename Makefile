.DEFAULT_GOAL := check

python_sources := apps packages scripts tests

.PHONY: check test fmt install-hooks generate-web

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

generate-web:
	@set -eu; \
		temp_dir=$$(mktemp -d); trap 'rm -rf "$$temp_dir"' EXIT; \
		uv run --locked python scripts/export_openapi.py > "$$temp_dir/openapi.json"; \
		pnpm --filter @argus/web exec openapi-typescript "$$temp_dir/openapi.json" -o "$$temp_dir/schema.d.ts"; \
		pnpm exec prettier --stdin-filepath apps/web/src/api/schema.d.ts \
			< "$$temp_dir/schema.d.ts" > "$$temp_dir/schema.formatted"; \
		mv "$$temp_dir/schema.formatted" apps/web/src/api/schema.d.ts

include infra/local.mk
