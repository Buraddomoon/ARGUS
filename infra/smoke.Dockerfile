FROM ghcr.io/astral-sh/uv:0.13.17@sha256:8378047194bd6f361220fb1a9af9cebb3f348ae967f2c7d5997d47fc3dd64fe9 AS uv
FROM node:26.15.0-slim@sha256:d1bc497dd8ceb2b022365a924f667bca16d1cfe64079911ede70f426a8346818 AS web-dependencies
WORKDIR /app
RUN npm install --global pnpm@12.30.0
COPY package.json pnpm-lock.yaml pnpm-workspace.yaml ./
COPY apps/web/package.json ./apps/web/package.json
RUN pnpm install --frozen-lockfile

FROM mcr.microsoft.com/playwright:v1.66.0-noble@sha256:34fd38488e4367bb217f88795119f8f07eb2822ee8684d7f24d3430945319bbe
COPY --from=uv /uv /usr/local/bin/uv
WORKDIR /app
COPY --from=web-dependencies /app /app
COPY .python-version pyproject.toml uv.lock ./
COPY apps/server ./apps/server
COPY apps/cli ./apps/cli
COPY packages/core ./packages/core
COPY packages/scanners ./packages/scanners
RUN UV_PYTHON_INSTALL_DIR=/opt/python UV_NO_CACHE=1 uv sync --locked --no-dev --no-editable --package argus-cli
COPY apps/web/playwright.config.ts apps/web/tsconfig.json ./apps/web/
COPY apps/web/tests/status.smoke.ts ./apps/web/tests/status.smoke.ts
ENV PATH="/app/.venv/bin:$PATH"
WORKDIR /app/apps/web
