from __future__ import annotations

import logging
from typing import Any

import httpx

from app.config import settings

logger = logging.getLogger(__name__)


class ApodexClient:
    """Optional enrichment layer for opportunity / market context."""

    def __init__(self, api_key: str | None = None, base_url: str | None = None) -> None:
        self.api_key = api_key if api_key is not None else settings.apodex_api_key
        self.base_url = (base_url or settings.apodex_base_url).rstrip("/")

    @property
    def enabled(self) -> bool:
        return bool(self.api_key.strip())

    async def enrich_opportunity(
        self,
        project_summary: str,
        hackathon_title: str,
        themes: list[str],
    ) -> dict[str, Any]:
        if not self.enabled:
            return {
                "ok": False,
                "error": "APODEX_API_KEY not configured",
                "enrichment": None,
            }

        payload = {
            "project_summary": project_summary,
            "hackathon": hackathon_title,
            "themes": themes,
            "task": "opportunity_enrichment",
        }
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(
                f"{self.base_url}/v1/enrich",
                headers=headers,
                json=payload,
            )
            if resp.status_code >= 400:
                logger.warning("Apodex enrich failed: %s", resp.text)
                return {"ok": False, "error": resp.text, "enrichment": None}
            return {"ok": True, "enrichment": resp.json()}
