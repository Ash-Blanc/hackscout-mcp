from __future__ import annotations

import logging
from typing import Any

import httpx

from app.config import settings

logger = logging.getLogger(__name__)


class FirecrawlClient:
    """Thin Firecrawl wrapper for hackathon page ingestion."""

    def __init__(self, api_key: str | None = None, base_url: str | None = None) -> None:
        self.api_key = api_key if api_key is not None else settings.firecrawl_api_key
        self.base_url = (base_url or settings.firecrawl_base_url).rstrip("/")

    @property
    def enabled(self) -> bool:
        return bool(self.api_key.strip())

    async def scrape(self, url: str, formats: list[str] | None = None) -> dict[str, Any]:
        if not self.enabled:
            return {
                "ok": False,
                "error": "FIRECRAWL_API_KEY not configured",
                "url": url,
                "markdown": "",
            }

        payload = {"url": url, "formats": formats or ["markdown"]}
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(
                f"{self.base_url}/scrape", headers=headers, json=payload
            )
            if resp.status_code >= 400:
                logger.warning("Firecrawl scrape failed: %s %s", resp.status_code, resp.text)
                return {
                    "ok": False,
                    "error": resp.text,
                    "status_code": resp.status_code,
                    "url": url,
                    "markdown": "",
                }
            data = resp.json()
            inner = data.get("data") or data
            return {
                "ok": True,
                "url": url,
                "markdown": inner.get("markdown") or "",
                "metadata": inner.get("metadata") or {},
                "raw": data,
            }

    async def extract_hackathon(self, url: str) -> dict[str, Any]:
        """Best-effort structured extract; falls back to markdown scrape."""
        if not self.enabled:
            return {"ok": False, "error": "FIRECRAWL_API_KEY not configured", "url": url}

        schema = {
            "type": "object",
            "properties": {
                "title": {"type": "string"},
                "themes": {"type": "array", "items": {"type": "string"}},
                "prizes": {"type": "array", "items": {"type": "string"}},
                "eligibility": {"type": "array", "items": {"type": "string"}},
                "judging_criteria": {"type": "array", "items": {"type": "string"}},
                "submission_deadline": {"type": "string"},
                "start_at": {"type": "string"},
                "end_at": {"type": "string"},
                "status": {"type": "string", "enum": ["upcoming", "ongoing", "ended", "unknown"]},
                "tracks": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "name": {"type": "string"},
                            "sponsor": {"type": "string"},
                            "prize": {"type": "string"},
                            "requirements": {
                                "type": "array",
                                "items": {"type": "string"},
                            },
                        },
                    },
                },
                "public_gallery_url": {"type": "string"},
                "rules_summary": {"type": "string"},
            },
        }
        payload = {
            "urls": [url],
            "prompt": (
                "Extract hackathon metadata: title, themes, prizes, eligibility, "
                "judging criteria, ISO-8601 start/end/submission-deadline timestamps when stated, "
                "current status only when stated or derivable from those dates, tracks/sponsor challenges, "
                "public gallery URL if present, and a short rules summary."
            ),
            "schema": schema,
        }
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        async with httpx.AsyncClient(timeout=120.0) as client:
            resp = await client.post(
                f"{self.base_url}/extract", headers=headers, json=payload
            )
            if resp.status_code >= 400:
                scraped = await self.scrape(url)
                return {
                    "ok": scraped.get("ok", False),
                    "url": url,
                    "extracted": None,
                    "markdown": scraped.get("markdown", ""),
                    "error": resp.text,
                }
            data = resp.json()
            return {
                "ok": True,
                "url": url,
                "extracted": data.get("data") or data,
                "raw": data,
            }
