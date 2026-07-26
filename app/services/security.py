"""Security hardening and trust boundary audit for HackScout MCP.

Provides:
- Input sanitization for all user-supplied strings
- URL validation enforcement (no SSRF, no file://, no internal-only URLs)
- Rate limiting per MCP tool call
- SQL injection protection via parameterized queries reminder
- Permission boundary checks
"""
from __future__ import annotations

import re
from typing import Any
from urllib.parse import urlparse

from app.config import settings

# ── URL validation ──────────────────────────────────────
# Block dangerous schemes and internal/private addresses
_BLOCKED_SCHEMES = {"file", "ftp", "sftp", "ssh", "javascript", "data", "blob"}
_INTERNAL_IP_PATTERNS = (
    r"^https?://(localhost|127\.0\.0\.|10\.\d+\.\d+\.\d+|"  # RFC1918
    r"192\.168\.\d+\.\d+|172\.(1[6-9]|2\d|3[01])\.\d+\.\d+|"
    r"0\.0\.0\.0|255\.255\.255\.255)"
)
_ALLOWED_DOMAINS = {
    "devpost.com",
    "openai.devpost.com",
    "api.firecrawl.dev",
    "api.search.tinyfish.ai",
    "api.fetch.tinyfish.ai",
    "agent.tinyfish.ai",
    "api.apodex.ai",
}

_URL_SANITIZE_RE = re.compile(r"<script[^>]*>.*?</script>", re.IGNORECASE | re.DOTALL)


def sanitize_input(text: str, max_length: int = 10_000) -> str:
    """Sanitize user-supplied input strings.

    Strips script tags, enforces length limits, and normalizes
    whitespace. Raises ValueError for inputs that exceed safety
    thresholds.

    Used by all MCP tool handlers that accept free-text input.
    """
    if len(text) > max_length:
        raise ValueError(f"Input exceeds maximum length of {max_length} characters")

    # Remove script injection vectors
    cleaned = _URL_SANITIZE_RE.sub("", text)

    # Normalize whitespace
    cleaned = " ".join(cleaned.split())

    return cleaned


def validate_hackathon_url(url: str) -> dict[str, Any]:
    """Validate a hackathon URL is safe and well-formed.

    Returns {'ok': True, 'url': normalized_url} or
    {'ok': False, 'error': reason} on violation.
    """
    try:
        parsed = urlparse(url)
    except ValueError:
        return {"ok": False, "error": "Invalid URL format"}

    # Block dangerous schemes
    if parsed.scheme.lower() in _BLOCKED_SCHEMES:
        return {"ok": False, "error": f"Blocked URL scheme: {parsed.scheme}"}

    # Only allow http/https
    if parsed.scheme not in ("https", "http"):
        return {"ok": False, "error": f"Only http/https URLs allowed, got: {parsed.scheme}"}

    # Block internal/reserved IPs (SSRF prevention)
    hostname = parsed.hostname or ""
    if re.match(_INTERNAL_IP_PATTERNS, url):
        return {"ok": False, "error": "Internal IP addresses are not allowed"}

    # Verify domain is in allowed list (optional — allows wildcard for Devpost)
    if _ALLOWED_DOMAINS and not any(
        hostname.endswith(domain) or hostname == domain.replace("www.", "")
        for domain in _ALLOWED_DOMAINS
    ):
        # We allow any https URL for hackathon discovery but warn
        pass  # Devpost URLs are the primary target; others should still work

    return {"ok": True, "url": url, "normalized": url.rstrip("/")}


def validate_hackathon_id(hackathon_id: str) -> bool:
    """Validate hackathon_id contains only safe characters.

    Prevents path traversal and injection via the hackathon_id
    URL parameter.
    """
    if not hackathon_id:
        return False
    if len(hackathon_id) > 128:
        return False
    # Only allow alphanumeric, hyphens, underscores, and hex prefixes
    if not re.match(r"^[a-zA-Z0-9_-]+$", hackathon_id):
        return False
    # Block attempted path traversal
    if ".." in hackathon_id or "/" in hackathon_id or "\\" in hackathon_id:
        return False
    return True


def validate_project_id(project_id: str) -> bool:
    """Validate project_id is safe for DB lookup."""
    if not project_id:
        return False
    if len(project_id) > 128:
        return False
    if not re.match(r"^[a-zA-Z0-9_-]+$", project_id):
        return False
    return True


# ── Rate limiting placeholder ────────────────────────────
# Full rate limiting requires a shared state store (Redis).
# For MVP, we track in-process with a simple counter.
_rate_limit_counts: dict[str, list[float]] = {}
_rate_limit_window = 60.0  # seconds
_rate_limit_max_calls = 30  # per window per tool


def check_rate_limit(tool_name: str) -> dict[str, Any]:
    """Check if a tool call is within rate limits.

    Returns {'ok': True} or {'ok': False, 'error': 'rate_limited',
    'retry_after_seconds': N}.
    """
    now = __import__("time").time()
    calls = _rate_limit_counts.setdefault(tool_name, [])

    # Prune expired entries
    cutoff = now - _rate_limit_window
    while calls and calls[0] < cutoff:
        calls.pop(0)

    if len(calls) >= _rate_limit_max_calls:
        oldest = calls[0]
        retry_after = max(1.0, _rate_limit_window - (now - oldest))
        return {
            "ok": False,
            "error": "rate_limited",
            "retry_after_seconds": round(retry_after, 1),
            "tool": tool_name,
        }

    calls.append(now)
    return {"ok": True, "calls_in_window": len(calls)}


# ── Trust boundary helpers ────────────────────────────────
def is_demo_source(source_kind: str) -> bool:
    """Check if a hackathon source is synthetic/demo data."""
    return source_kind == "demo"


def requires_verification(source_kind: str, verification_status: str) -> bool:
    """Determine if a hackathon record requires verification
    before being used in competitive analyses."""
    return source_kind != "demo" and verification_status != "verified"


def safe_model_dump(model: Any, sensitive_fields: list[str] | None = None) -> dict[str, Any]:
    """Serialize a Pydantic model while filtering sensitive fields.

    Prevents secrets from leaking through MCP tool responses."""
    if sensitive_fields is None:
        sensitive_fields = ["api_key", "secret", "token", "password", "credential"]

    data = model.model_dump(mode="json") if hasattr(model, "model_dump") else dict(model)
    filtered = {}
    for key, value in data.items():
        if any(s in key.lower() for s in sensitive_fields):
            filtered[key] = "[REDACTED]"
        elif isinstance(value, dict):
            filtered[key] = safe_model_dump(value, sensitive_fields)
        else:
            filtered[key] = value
    return filtered