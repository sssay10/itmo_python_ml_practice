# Backend API (FastAPI). Build from repository root:
#   docker build -f docker/backend.Dockerfile -t wine-ml-backend .
#
# Run (Postgres must be reachable, e.g. same compose network):
#   docker run --rm -p 8000:8000 -e DATABASE_URL=postgresql+psycopg://... wine-ml-backend

FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

WORKDIR /workspace

# API + Alembic (migrations run in compose via one-shot ``migrate`` service).
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-cache --no-dev --no-default-groups --group backend --group alembic

COPY backend ./backend
COPY alembic ./alembic
COPY alembic.ini ./

ENV PATH="/workspace/.venv/bin:${PATH}"

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--app-dir", "backend", "--host", "0.0.0.0", "--port", "8000"]
