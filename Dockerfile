FROM node:24-bookworm-slim AS web
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/index.html frontend/vite.config.ts frontend/tsconfig.json ./
COPY frontend/src ./src
RUN npm run build

FROM ghcr.io/astral-sh/uv:0.13.6 AS uv

FROM python:3.14-slim-bookworm
WORKDIR /app
ENV PATH="/app/backend/.venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
COPY --from=uv /uv /usr/local/bin/uv
COPY backend/pyproject.toml backend/uv.lock ./backend/
RUN uv sync --project backend --locked --no-dev --no-cache
COPY backend/archive_of_small_alibis ./backend/archive_of_small_alibis
COPY --from=web /app/frontend/dist ./frontend/dist
USER 65532:65532
EXPOSE 8000
CMD ["sh", "-c", "exec python -m uvicorn --app-dir backend archive_of_small_alibis.preview:app --host 0.0.0.0 --port \"${PORT:-8000}\" --no-access-log"]
