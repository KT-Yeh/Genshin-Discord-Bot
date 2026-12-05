FROM python:3.14-slim-bookworm AS builder

COPY --from=ghcr.io/astral-sh/uv:0.11.19 /uv /uvx /bin/

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends git build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml uv.lock ./
RUN UV_PROJECT_ENVIRONMENT=/app/.venv uv sync --locked --no-dev --no-install-project

COPY . .

FROM python:3.14-slim-bookworm

WORKDIR /app

COPY --from=builder /app /app
ENV PATH="/app/.venv/bin:${PATH}"

CMD ["bash", "start.sh"]
