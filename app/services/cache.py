"""Caching and performance utilities for HackScout MCP.

Provides:
- In-memory LRU cache for external API calls (Firecrawl, TinyFish, Apodex)
- Repository-level query cache to avoid repeated DB hits
- TTl-based cache invalidation aligned with hackathon verification windows
"""
from __future__ import annotations

import time
from collections import OrderedDict
from typing import Any, Callable, Generic, TypeVar

from app.config import settings

_T = TypeVar("_T")


class TTLCache(Generic[_T]):
    """LRU cache with TTL-based invalidation.

    Evicts entries that are either (a) older than ttl_seconds or
    (b) the cache is at capacity (LRU eviction).
    """

    def __init__(self, maxsize: int = 256, ttl_seconds: int = 300):
        self._cache: OrderedDict[str, tuple[_T, float]] = OrderedDict()
        self._maxsize = maxsize
        self._ttl = ttl_seconds

    def get(self, key: str) -> _T | None:
        entry = self._cache.get(key)
        if entry is None:
            return None
        value, inserted_at = entry
        if time.monotonic() - inserted_at > self._ttl:
            del self._cache[key]
            return None
        # Move to end (most recently used)
        self._cache.move_to_end(key)
        return value

    def set(self, key: str, value: _T) -> None:
        if key in self._cache:
            self._cache.move_to_end(key)
        self._cache[key] = (value, time.monotonic())
        if len(self._cache) > self._maxsize:
            self._cache.popitem(last=False)

    def invalidate(self, key: str) -> None:
        self._cache.pop(key, None)

    def invalidate_prefix(self, prefix: str) -> None:
        """Invalidate all keys starting with prefix."""
        to_remove = [k for k in self._cache if k.startswith(prefix)]
        for k in to_remove:
            del self._cache[k]

    def clear(self) -> None:
        self._cache.clear()

    @property
    def size(self) -> int:
        return len(self._cache)


# ── Per-Service TTL defaults ──────────────────────────────────────────
# Firecrawl results are stale after the event page changes (hours).
# TinyFish gallery data changes with new submissions.
# Apodex enrichment is non-critical — can be stale for days.
_FIRECRAWL_TTL = 3600 * 4  # 4 hours
_TINYFISH_TTL = 3600 * 2  # 2 hours
_APODEX_TTL = 3600 * 24  # 24 hours (enrichment is non-critical)
_REPOSITORY_TTL = 300  # 5 minutes for DB query results
_EMBEDDING_TTL = 3600 * 6  # 6 hours (embeddings are deterministic)

# ── Global cache instances ────────────────────────────────────────────
firecrawl_cache: TTLCache[dict[str, Any]] = TTLCache(
    maxsize=128, ttl_seconds=_FIRECRAWL_TTL
)
tinyfish_cache: TTLCache[dict[str, Any]] = TTLCache(
    maxsize=256, ttl_seconds=_TINYFISH_TTL
)
apodex_cache: TTLCache[dict[str, Any]] = TTLCache(
    maxsize=64, ttl_seconds=_APODEX_TTL
)
embedding_cache: TTLCache[list[float]] = TTLCache(
    maxsize=2048, ttl_seconds=_EMBEDDING_TTL
)
repository_cache: TTLCache[Any] = TTLCache(
    maxsize=32, ttl_seconds=_REPOSITORY_TTL
)


def cached_embed_text(text: str, embed_fn: Callable[[str], list[float]]) -> list[float]:
    """Embed text with caching — avoids redundant embedding calls for the
    same text across gallery clustering and similarity computations."""
    cache_key = f"embed:{hash(text)}"
    cached = embedding_cache.get(cache_key)
    if cached is not None:
        return cached
    result = embed_fn(text)
    embedding_cache.set(cache_key, result)
    return result


def invalidate_caches_for_hackathon(hackathon_id: str) -> None:
    """Invalidate all caches that depend on a hackathon's data.

    Call this after ingest_hackathon_url or extract_public_submissions
    so that stale cached results don't serve outdated data.
    """
    firecrawl_cache.invalidate_prefix(f"fc:{hackathon_id}")
    tinyfish_cache.invalidate_prefix(f"tf:{hackathon_id}")
    embedding_cache.invalidate_prefix(f"emb:{hackathon_id}")


def get_cache_stats() -> dict[str, Any]:
    """Return diagnostics for all cache layers."""
    return {
        "firecrawl": {"size": firecrawl_cache.size, "ttl_seconds": _FIRECRAWL_TTL},
        "tinyfish": {"size": tinyfish_cache.size, "ttl_seconds": _TINYFISH_TTL},
        "apodex": {"size": apodex_cache.size, "ttl_seconds": _APODEX_TTL},
        "embedding": {"size": embedding_cache.size, "ttl_seconds": _EMBEDDING_TTL},
        "repository": {"size": repository_cache.size, "ttl_seconds": _REPOSITORY_TTL},
        "total_entries": sum(
            c.size
            for c in [
                firecrawl_cache,
                tinyfish_cache,
                apodex_cache,
                embedding_cache,
                repository_cache,
            ]
        ),
    }