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

    def __init__(
        self,
        api_key: str | None = None,
        search_base_url: str | None = None,
        fetch_base_url: str | None = None,
        agent_base_url: str | None = None,
    ) -> None:
        self.api_key = api_key if api_key is not None else settings.tinyfish_api_key
        self.search_base_url = (search_base_url or settings.tinyfish_search_base_url).rstrip("/")
        self.fetch_base_url = (fetch_base_url or settings.tinyfish_fetch_base_url).rstrip("/")
        self.agent_base_url = (agent_base_url or settings.tinyfish_agent_base_url).rstrip("/")

    @property
    def enabled(self) -> bool:
        return bool(self.api_key.strip())

    def _headers(self) -> dict[str, str]:
        return {
            "X-API-Key": self.api_key,
            "Content-Type": "application/json",
        }

    async def search(self, query: str, limit: int = 5) -> dict[str, Any]:
        if not self.enabled:
            return {"ok": False, "error": "TINYFISH_API_KEY not configured", "results": []}

        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.get(
                self.search_base_url,
                headers=self._headers(),
                params={"query": query},
            )
            if resp.status_code >= 400:
                logger.warning("TinyFish search failed: %s", resp.text)
                return {"ok": False, "error": resp.text, "results": []}
            data = resp.json()
            results = data.get("results") if isinstance(data, dict) else data
            return {
                "ok": True,
                "results": list(results or [])[:limit],
                "raw": data,
                "endpoint": self.search_base_url,
            }

    async def fetch(self, url: str) -> dict[str, Any]:
        if not self.enabled:
            return {"ok": False, "error": "TINYFISH_API_KEY not configured", "url": url}

        async with httpx.AsyncClient(timeout=90.0) as client:
            resp = await client.post(
                self.fetch_base_url,
                headers=self._headers(),
                json={"urls": [url]},
            )
            if resp.status_code >= 400:
                return {"ok": False, "error": resp.text, "url": url}
            return {"ok": True, "url": url, "data": resp.json(), "endpoint": self.fetch_base_url}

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
            resp = await client.post(
                f"{self.agent_base_url}/v1/automation/run",
                headers=self._headers(),
                json=payload,
            )
            if resp.status_code < 400:
                data = resp.json()
                result = data.get("result") if isinstance(data, dict) else None
                submissions = result.get("submissions") if isinstance(result, dict) else []
                if data.get("status") == "COMPLETED":
                    return {
                        "ok": True,
                        "url": gallery_url,
                        "submissions": submissions or [],
                        "raw": data,
                        "endpoint": f"{self.agent_base_url}/v1/automation/run",
                        "run_id": data.get("run_id"),
                    }
            return {
                "ok": False,
                "error": resp.text if resp.status_code >= 400 else (data.get("error") or "TinyFish run did not complete"),
                "url": gallery_url,
                "submissions": [],
            }
