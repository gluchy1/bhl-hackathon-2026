# syntax=docker/dockerfile:1
# Single-container build: FastAPI serves /api and the built frontend (web/dist) on :8000.
# Keep tool versions aligned with root mise.toml and examples/demo-starter/mise.toml.

FROM node:26.13.1-trixie-slim AS web
RUN npm install --global pnpm@12.22.0
WORKDIR /web
COPY web/package.json web/pnpm-lock.yaml web/pnpm-workspace.yaml ./
RUN pnpm install --frozen-lockfile
COPY web/ ./
RUN pnpm exec vp build

FROM python:3.14.10-slim-trixie AS api
COPY --from=ghcr.io/astral-sh/uv:0.13.9 /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never \
    UV_PROJECT_ENVIRONMENT=/app/.venv
WORKDIR /src
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-default-groups --no-install-project
COPY src ./src
RUN uv sync --locked --no-default-groups --no-editable

FROM python:3.14.10-slim-trixie
RUN useradd --create-home --uid 1000 app && mkdir /data && chown app /data
COPY --from=api /app/.venv /app/.venv
COPY --from=web /web/dist /app/web
ENV PATH=/app/.venv/bin:$PATH PYTHONUNBUFFERED=1 \
    DEMO_WEB_DIST=/app/web DEMO_DATA_DIR=/data PORT=8000
USER app
WORKDIR /app
EXPOSE 8000
VOLUME /data
HEALTHCHECK --interval=30s --timeout=5s --start-period=30s \
  CMD python -c "import os, urllib.request; urllib.request.urlopen(f'http://127.0.0.1:{os.environ[\"PORT\"]}/api/health')"
# One worker keeps the in-memory JobStore consistent across polling requests
CMD ["sh", "-c", "exec uvicorn demo_api.main:app --host 0.0.0.0 --port \"$PORT\" --proxy-headers --forwarded-allow-ips '*'"]
