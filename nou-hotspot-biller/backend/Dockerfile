# NOU Hotspot Biller backend image.
# Python 3.12, uv-managed dependencies, non-root runtime, no secrets baked in.

FROM python:3.12-slim AS base

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PATH="/app/.venv/bin:$PATH"

RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates curl \
    && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:0.4.20 /uv /uvx /usr/local/bin/

WORKDIR /app

# Dependency layer first so source changes do not re-resolve the graph.
COPY pyproject.toml ./
RUN uv venv /app/.venv \
    && uv pip install --python /app/.venv/bin/python \
       "fastapi==0.115.0" "uvicorn[standard]==0.32.0" "gunicorn==23.0.0" \
       "pydantic==2.9.2" "pydantic-settings==2.6.0" "sqlalchemy[asyncio]==2.0.35" \
       "alembic==1.13.3" "asyncpg==0.30.0" "celery[redis]==5.4.0" "redis==5.0.8" \
       "httpx==0.27.2" "cryptography==43.0.1" "prometheus-client==0.21.0" \
       "opentelemetry-api==1.27.0" "opentelemetry-sdk==1.27.0" \
       "opentelemetry-exporter-otlp-proto-grpc==1.27.0" \
       "opentelemetry-instrumentation-fastapi==0.48b0" \
       "opentelemetry-instrumentation-sqlalchemy==0.48b0" \
       "opentelemetry-instrumentation-redis==0.48b0" "python-multipart==0.0.12" \
    && uv pip install --python /app/.venv/bin/python \
       "pytest==8.3.3" "pytest-asyncio==0.24.0" "pytest-cov==5.0.0" \
       "hypothesis==6.112.1" "ruff==0.7.0" "mypy==1.13.0" "types-redis==5.0.8" \
       "openapi-spec-validator==0.7.1"

COPY src ./src
COPY alembic ./alembic
COPY alembic.ini ./
COPY scripts ./scripts
COPY tests ./tests

ENV PYTHONPATH=/app/src

RUN groupadd --system --gid 10001 nou \
    && useradd --system --uid 10001 --gid nou --no-create-home nou \
    && chown -R nou:nou /app

USER nou

EXPOSE 8000

HEALTHCHECK --interval=15s --timeout=5s --start-period=20s --retries=5 \
  CMD python -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8000/v1/health')"

CMD ["gunicorn", "nou.main:app", "--worker-class", "uvicorn.workers.UvicornWorker", \
     "--workers", "2", "--bind", "0.0.0.0:8000", "--access-logfile", "-"]
