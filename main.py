"""Entrypoint shim — prefer `uv run hackscout-mcp` or `python -m app.main`."""

from app.main import main

if __name__ == "__main__":
    main()
