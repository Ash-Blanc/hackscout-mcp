from __future__ import annotations

import logging
from typing import Any

import httpx

from app.config import settings

logger = logging.getLogger(__name__)


class TinyFishClient:
    """TinyFish client for dynamic gallery extraction.

    A missing key or failed extraction is an explicit live-extraction failure; callers
    may return cached data only when they label it as cached. Endpoint paths are
    configurable via base_url; TinyFish may evolve — keep this adapter isolated.
    """

    def __init__(self, api_key: str | None = None, base_url: str | None = None) -> None:
        self.api_key = api_key if api_key is not None else settings.tinyfish_api_key
        self.base_url = (base_url or settings.tinyfish_base_url).rstrip("/")

    @property
    def enabled(self) -> bool:
        return bool(self.api_key.strip())

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    async def search(self, query: str, limit: int = 5) -> dict[str, Any]:
        if not self.enabled:
            return {"ok": False, "error": "TINYFISH_API_KEY not configured", "results": []}

        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(
                f"{self.base_url}/v1/search",
                headers=self._headers(),
                json={"query": query, "limit": limit},
            )
            if resp.status_code >= 400:
                logger.warning("TinyFish search failed: %s", resp.text)
                return {"ok": False, "error": resp.text, "results": []}
            return {"ok": True, "results": resp.json()}

    async def fetch(self, url: str) -> dict[str, Any]:
        if not self.enabled:
            return {"ok": False, "error": "TINYFISH_API_KEY not configured", "url": url}

        async with httpx.AsyncClient(timeout=90.0) as client:
            resp = await client.post(
                f"{self.base_url}/v1/fetch",
                headers=self._headers(),
                json={"url": url},
            )
            if resp.status_code >= 400:
                return {"ok": False, "error": resp.text, "url": url}
            return {"ok": True, "url": url, "data": resp.json()}

    async def extract_gallery(
        self, gallery_url: str, page_limit: int | None = None
    ) -> dict[str, Any]:
        """Agentic extraction of public project cards from a gallery URL."""
        if not self.enabled:
            return {
                "ok": False,
                "error": "TINYFISH_API_KEY not configured",
                "url": gallery_url,
                "submissions": [],
            }

        prompt = (
            "Open this public hackathon project gallery. Enumerate visible project cards "
            "across pagination. For each project extract: title, tagline, description, "
            "team name, tracks, demo/repo/video URLs, and topic tags. "
            "Only use publicly visible information. Return JSON list under 'submissions'."
        )
        if page_limit:
            prompt += f" Stop after {page_limit} pages."

        payload = {
            "url": gallery_url,
            "goal": prompt,
            "output_schema": {
                "type": "object",
                "properties": {
                    "submissions": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "title": {"type": "string"},
                                "tagline": {"type": "string"},
                                "description": {"type": "string"},
                                "team_name": {"type": "string"},
                                "tracks": {
                                    "type": "array",
                                    "items": {"type": "string"},
                                },
                                "demo_url": {"type": "string"},
                                "repo_url": {"type": "string"},
                                "video_url": {"type": "string"},
                                "topics": {
                                    "type": "array",
                                    "items": {"type": "string"},
                                },
                            },
                        },
                    }
                },
            },
        }

        async with httpx.AsyncClient(timeout=180.0) as client:
            # Prefer agent endpoint; fall back to fetch if unavailable.
            for path in ("/v1/agent", "/v1/browser/run"):
                resp = await client.post(
                    f"{self.base_url}{path}",
                    headers=self._headers(),
                    json=payload,
                )
                if resp.status_code < 400:
                    data = resp.json()
                    submissions = (
                        data.get("submissions")
                        or (data.get("data") or {}).get("submissions")
                        or []
                    )
                    return {
                        "ok": True,
                        "url": gallery_url,
                        "submissions": submissions,
                        "raw": data,
                        "endpoint": path,
                    }
            return {
                "ok": False,
                "error": resp.text,
                "url": gallery_url,
                "submissions": [],
            }
