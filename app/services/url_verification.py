"""Public URL verification for hackathon records.

Verification is intentionally separate from extraction: a page is not a live
opportunity merely because its URL contains a familiar platform or gallery path.
"""

from __future__ import annotations

import re
import asyncio
import ipaddress
import socket
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urljoin, urlparse

import httpx

_TITLE_RE = re.compile(r"<title[^>]*>\s*(.*?)\s*</title>", re.IGNORECASE | re.DOTALL)
_HACKATHON_SIGNALS = (
    "hackathon",
    "hack day",
    "build challenge",
    "buildathon",
    "project gallery",
    "submission deadline",
)


def validate_public_http_url(url: str) -> str | None:
    """Reject malformed and local URLs before an MCP server makes a request."""
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return "URL must be an absolute http(s) URL"
    host = (parsed.hostname or "").lower()
    if host == "localhost" or host.endswith(".localhost") or host in {"0.0.0.0", "::1"}:
        return "Local URLs cannot be verified"
    return None


async def _ensure_public_host(url: str) -> str | None:
    """Resolve a host and reject loopback, private, link-local, and reserved IPs."""
    parsed = urlparse(url)
    host = parsed.hostname
    if not host:
        return "URL has no host"
    try:
        addresses = await asyncio.get_running_loop().getaddrinfo(
            host,
            parsed.port or (443 if parsed.scheme == "https" else 80),
            type=socket.SOCK_STREAM,
        )
    except OSError as exc:
        return f"Could not resolve host: {exc}"
    resolved = {entry[4][0] for entry in addresses}
    if not resolved:
        return "Host did not resolve to an address"
    for address in resolved:
        try:
            if not ipaddress.ip_address(address).is_global:
                return "URL resolves to a non-public network address"
        except ValueError:
            return "Host resolved to an invalid address"
    return None


def _page_title(html: str) -> str | None:
    match = _TITLE_RE.search(html)
    if not match:
        return None
    return re.sub(r"\s+", " ", match.group(1)).strip()[:300] or None


def _has_hackathon_signal(*texts: str | None) -> tuple[bool, list[str]]:
    haystack = " ".join(text for text in texts if text).lower()
    found = [signal for signal in _HACKATHON_SIGNALS if signal in haystack]
    return bool(found), found


async def verify_public_hackathon_url(url: str) -> dict[str, Any]:
    """Visit a public page and return evidence that it represents a hackathon.

    This lightweight HTTP verifier is deliberately credential-free. TinyFish remains
    the optional browser extractor for dynamic galleries; callers must not treat a
    TinyFish failure as a successful verification.
    """
    invalid = validate_public_http_url(url)
    checked_at = datetime.now(timezone.utc).isoformat()
    if invalid:
        return {
            "ok": False,
            "url": url,
            "checked_at": checked_at,
            "method": "direct_http",
            "error": invalid,
        }

    current_url = url
    try:
        async with httpx.AsyncClient(
            timeout=20.0,
            follow_redirects=False,
            headers={"User-Agent": "HackScout URL verifier/0.1"},
        ) as client:
            for _ in range(5):
                unsafe = await _ensure_public_host(current_url)
                if unsafe:
                    return {
                        "ok": False,
                        "url": url,
                        "checked_at": checked_at,
                        "method": "direct_http",
                        "error": unsafe,
                    }
                response = await client.get(current_url)
                if response.status_code not in {301, 302, 303, 307, 308}:
                    break
                location = response.headers.get("location")
                if not location:
                    break
                current_url = urljoin(str(response.url), location)
            else:
                return {
                    "ok": False,
                    "url": url,
                    "checked_at": checked_at,
                    "method": "direct_http",
                    "error": "Too many redirects",
                }
    except httpx.HTTPError as exc:
        return {
            "ok": False,
            "url": url,
            "checked_at": checked_at,
            "method": "direct_http",
            "error": str(exc),
        }

    content_type = response.headers.get("content-type", "")
    body = response.text[:500_000] if "text" in content_type or "html" in content_type else ""
    title = _page_title(body)
    has_signal, signals = _has_hackathon_signal(str(response.url), title, body)
    ok = response.is_success and has_signal
    return {
        "ok": ok,
        "url": url,
        "final_url": str(response.url),
        "checked_at": checked_at,
        "method": "direct_http",
        "http_status": response.status_code,
        "content_type": content_type,
        "title": title,
        "hackathon_signals": signals,
        "error": None if ok else "Page was unreachable or lacked hackathon evidence",
    }
