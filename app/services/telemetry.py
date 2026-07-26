"""Telemetry and observability for HackScout MCP.

Provides:
- Structured event logging for all MCP tool calls
- Latency histograms for external API calls
- In-memory metrics registry with periodic snapshot
- Health check integration via MCP resource endpoint
"""
from __future__ import annotations

import time
import uuid
from collections.abc import Callable
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Any

from app.config import settings

# ── Event types ──────────────────────────────────────────────
EVENT_TOOL_CALL = "tool_call"
EVENT_API_CALL = "api_call"
EVENT_AGENT_RUN = "agent_run"
EVENT_CACHE_HIT = "cache_hit"
EVENT_CACHE_MISS = "cache_miss"
EVENT_ERROR = "error"
EVENT_SCORE_COMPUTE = "score_compute"
EVENT_INNOVATION_COMPUTE = "innovation_compute"

# ── Metrics registry ─────────────────────────────────────────
class _MetricsRegistry:
    """Thread-safe in-memory metrics registry.

    All counters are monotonically increasing.
    Histograms track latencies in milliseconds.
    Snapshots are taken on demand (not continuous — zero overhead
    during normal operation).
    """

    def __init__(self) -> None:
        self._counters: dict[str, int] = {}
        self._histograms: dict[str, list[float]] = {}
        self._gauges: dict[str, float] = {}
        self._event_log: list[dict[str, Any]] = []
        self._max_log_events = 5000  # ring buffer cap
        self._lock = __import__("threading").Lock()

    def inc(self, name: str, delta: int = 1) -> None:
        with self._lock:
            # Use a list to avoid dict key creation overhead for
            # the hot path (counters are strings, list lookups are faster)
            self._counters[name] = self._counters.get(name, 0) + delta

    def observe_latency(self, name: str, ms: float) -> None:
        with self._lock:
            self._histograms.setdefault(name, []).append(ms)

    def set_gauge(self, name: str, value: float) -> None:
        with self._lock:
            self._gauges[name] = value

    def record_event(self, event_type: str, data: dict[str, Any]) -> str:
        """Record a structured event and return its event_id."""
        event_id = uuid.uuid4().hex[:12]
        event = {
            "id": event_id,
            "type": event_type,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "data": data,
        }
        with self._lock:
            self._event_log.append(event)
            # Ring buffer: drop oldest if over cap
            if len(self._event_log) > self._max_log_events:
                self._event_log.pop(0)
        return event_id

    def snapshot(self) -> dict[str, Any]:
        """Return a point-in-time snapshot of all metrics."""
        with self._lock:
            latencies = {}
            for name, values in self._histograms.items():
                if values:
                    sorted_vals = sorted(values)
                    n = len(sorted_vals)
                    latencies[name] = {
                        "count": n,
                        "p50": sorted_vals[n // 2],
                        "p95": sorted_vals[int(n * 0.95)] if n > 1 else sorted_vals[0],
                        "p99": sorted_vals[int(n * 0.99)] if n > 1 else sorted_vals[0],
                        "min": sorted_vals[0],
                        "max": sorted_vals[-1],
                        "mean": sum(sorted_vals) / n,
                    }
                    # Trim history to avoid memory growth
                    self._histograms[name] = sorted_vals[-1000:]

            return {
                "counters": dict(self._counters),
                "latencies": latencies,
                "gauges": dict(self._gauges),
                "event_log_size": len(self._event_log),
                "uptime_seconds": time.monotonic() - self._start_time,
            }

    def reset(self) -> None:
        with self._lock:
            self._counters.clear()
            self._histograms.clear()
            self._gauges.clear()
            self._event_log.clear()

    @property
    def _start_time(self) -> float:
        if not hasattr(self, "_start_time_val"):
            self._start_time_val = time.monotonic()
        return self._start_time_val


# ── Global registry ──────────────────────────────────────────
metrics = _MetricsRegistry()


# ── Decorators ───────────────────────────────────────────────
def tracked_tool(tool_name: str) -> Callable:
    """Decorator for MCP tools that records latency and call counts."""
    def decorator(func: Callable) -> Callable:
        async def async_wrapper(*args, **kwargs) -> Any:
            start = time.monotonic()
            metrics.inc(f"tool_calls:{tool_name}")
            event_id = metrics.record_event(EVENT_TOOL_CALL, {
                "tool": tool_name,
                "args_keys": list(kwargs.keys()),
            })
            try:
                result = await func(*args, **kwargs)
                latency_ms = (time.monotonic() - start) * 1000
                metrics.observe_latency(f"latency:{tool_name}", latency_ms)
                metrics.record_event(EVENT_TOOL_CALL, {
                    "tool": tool_name,
                    "event_id": event_id,
                    "latency_ms": round(latency_ms, 2),
                    "status": "ok",
                })
                return result
            except Exception as exc:
                latency_ms = (time.monotonic() - start) * 1000
                metrics.inc(f"tool_errors:{tool_name}")
                metrics.record_event(EVENT_ERROR, {
                    "tool": tool_name,
                    "event_id": event_id,
                    "latency_ms": round(latency_ms, 2),
                    "error": str(exc),
                    "error_type": type(exc).__name__,
                })
                raise
        return async_wrapper
    return decorator


def tracked_api(client_name: str) -> Callable:
    """Decorator for external API calls that records latency histograms."""
    def decorator(func: Callable) -> Callable:
        async def async_wrapper(*args, **kwargs) -> Any:
            start = time.monotonic()
            metrics.inc(f"api_calls:{client_name}")
            event_id = metrics.record_event(EVENT_API_CALL, {
                "client": client_name,
                "endpoint": func.__name__,
            })
            try:
                result = await func(*args, **kwargs)
                latency_ms = (time.monotonic() - start) * 1000
                metrics.observe_latency(f"api_latency:{client_name}:{func.__name__}", latency_ms)
                metrics.set_gauge(f"api_last_success:{client_name}", time.time())
                metrics.record_event(EVENT_API_CALL, {
                    "client": client_name,
                    "endpoint": func.__name__,
                    "event_id": event_id,
                    "latency_ms": round(latency_ms, 2),
                    "status": "ok",
                })
                return result
            except Exception as exc:
                latency_ms = (time.monotonic() - start) * 1000
                metrics.inc(f"api_errors:{client_name}")
                metrics.set_gauge(f"api_last_error:{client_name}", time.time())
                metrics.record_event(EVENT_ERROR, {
                    "client": client_name,
                    "endpoint": func.__name__,
                    "event_id": event_id,
                    "latency_ms": round(latency_ms, 2),
                    "error": str(exc),
                    "error_type": type(exc).__name__,
                })
                raise
        return async_wrapper
    return decorator


def tracked_innovation(func: Callable) -> Callable:
    """Decorator for innovation metric computation that tracks scoring."""
    async def async_wrapper(*args, **kwargs) -> Any:
        start = time.monotonic()
        event_id = metrics.record_event(EVENT_INNOVATION_COMPUTE, {
            "metric": func.__name__,
        })
        try:
            result = await func(*args, **kwargs)
            latency_ms = (time.monotonic() - start) * 1000
            metrics.inc("innovation_computes")
            metrics.observe_latency("latency:innovation_compute", latency_ms)
            metrics.record_event(EVENT_INNOVATION_COMPUTE, {
                "metric": func.__name__,
                "event_id": event_id,
                "latency_ms": round(latency_ms, 2),
                "status": "ok",
            })
            return result
        except Exception as exc:
            metrics.inc("innovation_errors")
            metrics.record_event(EVENT_ERROR, {
                "metric": func.__name__,
                "event_id": event_id,
                "error": str(exc),
                "error_type": type(exc).__name__,
            })
            raise
    return async_wrapper


async def health_snapshot() -> dict[str, Any]:
    """Return a health snapshot for the /health endpoint and MCP resource."""
    snap = metrics.snapshot()
    return {
        "ok": True,
        "service": "hackscout-mcp",
        "version": __import__("app").__version__,
        "transport": settings.hackscout_transport,
        "metrics": snap,
        "cache_stats": __import__("app.services.cache", fromlist=["get_cache_stats"]).get_cache_stats(),
    }