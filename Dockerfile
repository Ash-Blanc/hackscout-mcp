# HackScout MCP — remote HTTP image (Fly.io / Render / Railway)
FROM python:3.12-slim-bookworm

COPY --from=ghcr.io/astral-sh/uv:0.7.12 /uv /usr/local/bin/uv

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    HACKSCOUT_TRANSPORT=http \
    HACKSCOUT_HOST=0.0.0.0 \
    HACKSCOUT_PORT=8000 \
    HACKSCOUT_HTTP_PATH=/mcp \
    HACKSCOUT_DB_PATH=/data/hackscout.db \
    HACKSCOUT_LOG_LEVEL=INFO

# Dependency layer
COPY pyproject.toml uv.lock README.md ./
COPY app ./app
RUN uv sync --frozen --no-dev

# Persist SQLite across restarts when a volume is mounted at /data
RUN mkdir -p /data

EXPOSE 8000

# Health is served by FastMCP custom route /health
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3)"

CMD ["uv", "run", "hackscout-mcp"]
