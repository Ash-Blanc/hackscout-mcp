from __future__ import annotations

import logging
from typing import Any
from urllib.parse import urlparse

import httpx

from app.config import settings

logger = logging.getLogger(__name__)


def _valid_url(url: str) -> bool:
    parsed = urlparse(url)
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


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
        if not _valid_url(url) or not _valid_url(self.base_url):
            return {"ok": False, "error": "Invalid scrape URL or Firecrawl base URL", "url": url, "markdown": ""}

        payload = {"url": url, "formats": formats or ["markdown"]}
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                resp = await client.post(f"{self.base_url}/scrape", headers=headers, json=payload)
            if resp.status_code >= 400:
                logger.warning("Firecrawl scrape failed: %s %s", resp.status_code, resp.text)
                return {"ok": False, "error": resp.text, "status_code": resp.status_code, "url": url, "markdown": ""}
            data = resp.json()
            inner = data.get("data") or data
            if not isinstance(inner, dict):
                return {"ok": False, "error": "Unexpected Firecrawl scrape response", "url": url, "markdown": ""}
            return {"ok": True, "url": url, "markdown": inner.get("markdown") or "", "metadata": inner.get("metadata") or {}, "raw": data}
        except (httpx.HTTPError, ValueError) as exc:
            logger.warning("Firecrawl scrape transport/response error: %s", exc)
            return {"ok": False, "error": f"firecrawl_error: {exc}", "url": url, "markdown": ""}

    async def extract_hackathon(self, url: str) -> dict[str, Any]:
        """Best-effort structured extract grounded in a live page scrape.

        Firecrawl's /v1/extract is deprecated and often returns only a job id with no
        fields. Prefer /scrape markdown + metadata, then lightly parse. Never invent
        a title when the page does not provide one.
        """
        if not self.enabled:
            return {"ok": False, "error": "FIRECRAWL_API_KEY not configured", "url": url}

        scraped = await self.scrape(url)
        if not scraped.get("ok"):
            return {
                "ok": False,
                "url": url,
                "extracted": None,
                "markdown": scraped.get("markdown", ""),
                "error": scraped.get("error") or "scrape failed",
                "raw": scraped,
            }

        markdown = scraped.get("markdown") or ""
        metadata = scraped.get("metadata") or {}
        extracted = _parse_hackathon_from_scrape(url, markdown, metadata)

        # Optional: attempt legacy /extract only if scrape left title empty.
        if not extracted.get("title"):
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
                    "status": {
                        "type": "string",
                        "enum": ["upcoming", "ongoing", "ended", "unknown"],
                    },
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
            try:
                async with httpx.AsyncClient(timeout=120.0) as client:
                    resp = await client.post(
                        f"{self.base_url}/extract", headers=headers, json=payload
                    )
                if resp.status_code < 400:
                    data = resp.json()
                    candidate = data.get("data") or data
                    if isinstance(candidate, dict) and str(candidate.get("title") or "").strip():
                        extracted = {**extracted, **{k: v for k, v in candidate.items() if v}}
            except Exception as exc:  # noqa: BLE001 — best-effort enrichment only
                logger.warning("Firecrawl extract enrichment failed: %s", exc)

        if not str(extracted.get("title") or "").strip():
            return {
                "ok": False,
                "url": url,
                "extracted": extracted,
                "markdown": markdown,
                "error": "Could not ground a page title from scrape metadata/markdown",
                "raw": scraped.get("raw"),
            }

        return {
            "ok": True,
            "url": url,
            "extracted": extracted,
            "markdown": markdown,
            "raw": scraped.get("raw"),
        }


def _parse_hackathon_from_scrape(
    url: str, markdown: str, metadata: dict[str, Any]
) -> dict[str, Any]:
    """Ground a minimal hackathon record in scraped page text (no LLM inventing)."""
    import re

    raw_title = str(
        metadata.get("title")
        or metadata.get("ogTitle")
        or metadata.get("og:title")
        or ""
    ).strip()
    # Devpost titles often: "OpenAI Build Week: … - Devpost"
    title = raw_title
    for suffix in (" - Devpost", " | Devpost", " – Devpost"):
        if title.endswith(suffix):
            title = title[: -len(suffix)].strip()
    if ":" in title and len(title) > 80:
        # Prefer left segment when subtitle is long marketing copy
        left = title.split(":", 1)[0].strip()
        if 3 <= len(left) <= 80:
            title = left

    if not title:
        m = re.search(r"^#\s+(.+)$", markdown, re.MULTILINE)
        if m:
            title = m.group(1).strip()
        else:
            m = re.search(r"^###\s+\[([^\]]+)\]", markdown, re.MULTILINE)
            if m:
                title = m.group(1).strip()

    themes: list[str] = []
    for pattern in (
        r"(?i)themes?\s*[:\-]\s*(.+)",
        r"(?i)categories?\s*[:\-]\s*(.+)",
    ):
        m = re.search(pattern, markdown)
        if m:
            chunk = m.group(1)
            for p in re.split(r"[,|/•]|\n", chunk):
                cleaned = re.sub(r"[#*_`]+", "", p).strip(" •-\t")
                if 2 < len(cleaned) < 48:
                    themes.append(cleaned)
            break
    # Common ML/AI tags if mentioned as plain words (avoid markdown heading junk)
    for tag in ("Machine Learning", "AI", "DevOps", "Productivity", "Education", "Developer Tools"):
        if re.search(rf"(?i)\b{re.escape(tag)}\b", markdown) and tag not in themes:
            themes.append(tag)
    themes = [t for t in themes if not t.startswith("#") and "http" not in t.lower()]

    prizes: list[str] = []
    for m in re.finditer(r"\$[\d,]+(?:\s*(?:in\s+)?(?:cash|prizes?|USD))?", markdown, re.I):
        prizes.append(m.group(0).strip())
    prizes = list(dict.fromkeys(prizes))[:12]

    deadline = None
    dm = re.search(
        r"(?i)deadline[:\s]+([A-Za-z]+\s+\d{1,2},\s+\d{4}(?:\s*@\s*[\d:]+\s*[ap]m\s*\w+)?)|deadline[:\s]+(\d{4}-\d{2}-\d{2})",
        markdown,
    )
    if dm:
        deadline = (dm.group(1) or dm.group(2) or "").strip() or None

    tracks: list[dict[str, Any]] = []
    # Lines like "1st Place | Developer Tools" or "## Education"
    for m in re.finditer(
        r"(?i)(?:1st|2nd|3rd)\s+place\s*[|:—-]\s*([A-Za-z][A-Za-z0-9 &/+\-]{2,40})",
        markdown,
    ):
        name = m.group(1).strip()
        if name and name.lower() not in {t["name"].lower() for t in tracks}:
            tracks.append({"name": name, "sponsor": None, "prize": None, "requirements": []})
    for name in (
        "Apps for Your Life",
        "Apps for your life",
        "Work and productivity",
        "Work & Productivity",
        "Developer tools",
        "Developer Tools",
        "Education",
    ):
        if re.search(rf"(?i)\b{re.escape(name)}\b", markdown):
            canon = name.title() if name.lower() == "education" else name
            if canon.lower() not in {t["name"].lower() for t in tracks}:
                tracks.append({"name": canon, "sponsor": None, "prize": None, "requirements": []})

    gallery = None
    gm = re.search(r"(?i)(https?://[^\s\)]+(?:gallery|projects|submissions)[^\s\)]*)", markdown)
    if gm:
        gallery = gm.group(1).rstrip(").,")
    if not gallery and "devpost.com" in url:
        # Many Devpost events expose /project-gallery
        gallery = url.rstrip("/") + "/project-gallery"

    status = "unknown"
    # Prefer explicit whole-page end markers over incidental "ended" words in nav/footer.
    if re.search(
        r"(?i)this hackathon has ended|hacking (?:has )?ended|winners?\s+(?:have been )?announced",
        markdown,
    ):
        status = "ended"
    elif re.search(
        r"(?i)join\s+hackathon|1 more day to deadline|days?\s+left|submit\s+(?:a\s+)?project|deadline[:\s]",
        markdown,
    ):
        status = "ongoing"
    elif re.search(r"(?i)\bupcoming\b|starts?\s+(?:on|at)\b|hacking starts", markdown):
        status = "upcoming"
    elif re.search(r"(?i)\bongoing\b", markdown):
        status = "ongoing"

    rules_summary = ""
    if markdown:
        # First substantial paragraph after requirements/what to build
        m = re.search(
            r"(?i)(?:what to (?:build|submit)|requirements|how to participate)\s*\n+(.+?)(?:\n#|\n\n\n|$)",
            markdown,
            re.DOTALL,
        )
        if m:
            rules_summary = re.sub(r"\s+", " ", m.group(1)).strip()[:800]

    return {
        "title": title,
        "themes": themes[:16],
        "prizes": prizes,
        "eligibility": [],
        "judging_criteria": [],
        "submission_deadline": deadline,
        "start_at": None,
        "end_at": None,
        "status": status,
        "tracks": tracks[:12],
        "public_gallery_url": gallery,
        "rules_summary": rules_summary,
        "source": "firecrawl_scrape_parse",
    }
