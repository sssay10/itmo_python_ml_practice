# Streamlit UI — isolated deps from ``streamlit_app/pyproject.toml``.
# Build from repository root:
#   docker build -f docker/streamlit.Dockerfile -t wine-ml-streamlit .

FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim

ENV PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    STREAMLIT_SERVER_HEADLESS=true \
    STREAMLIT_BROWSER_GATHER_USAGE_STATS=false

WORKDIR /app

COPY streamlit_app/pyproject.toml streamlit_app/uv.lock ./

RUN uv sync --frozen --no-cache --no-dev --no-install-project

COPY streamlit_app/app.py ./app.py

EXPOSE 8501

# Default API URL inside compose network (override if needed).
ENV STREAMLIT_API_BASE_URL=http://backend:8000

CMD ["uv", "run", "streamlit", "run", "app.py", "--server.address=0.0.0.0", "--server.port", "8501"]
