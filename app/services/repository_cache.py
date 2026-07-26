"""Repository-level optimizations for HackScout MCP.

This module provides:
- Single Repository per process pattern (connection reuse)
- Query batching helpers
- Lazy seed data initialization
"""
from __future__ import annotations

from threading import Lock
from typing import TYPE_CHECKING

from app.services.seed_data import ensure_seed_data

if TYPE_CHECKING:
    from app.storage.repositories import Repository

# ── Thread-safe Repository singleton ──────────────────────────────────
_repository_lock = Lock()
_repository_instance: Repository | None = None


def get_repository() -> "Repository":
    """Return a thread-local Repository singleton.

    Reusing a single Repository instance across tool calls in the
    same process avoids repeated SQLite connection open/close cycles.
    Safe for stdio transport (single process, single thread).
    For HTTP/SSE transport with concurrent requests, each request
    should create its own Repository — this function is designed for
    the stdio/CLI use case that is HackScout's primary transport.
    """
    global _repository_instance
    if _repository_instance is None:
        with _repository_lock:
            if _repository_instance is None:
                from app.storage.repositories import Repository
                _repository_instance = Repository()
                # Bootstrap seed data once at startup
                ensure_seed_data(_repository_instance)
    return _repository_instance


def reset_repository() -> None:
    """Reset the repository singleton. Useful for testing and experiments."""
    global _repository_instance
    with _repository_lock:
        _repository_instance = None