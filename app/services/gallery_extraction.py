"""Shared live gallery extraction used by MCP tools and scout agents."""

from __future__ import annotations

import hashlib
import logging
import re
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urlparse

from app.models.hackathon import Hackathon
from app.models.submission import PublicSubmission
from app.services.embeddings import embed_text
from app.services.firecrawl_client import FirecrawlClient
from app.services.tinyfish_client import TinyFishClient
from app.storage.repositories import Repository

logger = logging.getLogger(__name__)


def _valid_public_url(url: str | None) -> bool:
    """Accept only absolute HTTP(S) gallery URLs before giving them to a client."""
    parsed = urlparse(url or "")
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def _store_raw_submissions(
    repo: Repository,
    hackathon: Hackathon,
    raws: list[dict[str, Any]],
    *,
    source_kind: str,
) -> int:
    now = datetime.now(timezone.utc)
    stored = 0
    for i, raw in enumerate(raws):
        if not isinstance(raw, dict):
            continue
        title = str(raw.get("title") or "").strip() or f"Submission {i + 1}"
        sid = (
            source_kind[:2]
            + "-"
            + hashlib.sha1(f"{hackathon.id}:{title}".encode()).hexdigest()[:10]
        )
        topics = list(raw.get("topics") or [])
        desc = str(raw.get("description") or "")
        tagline = str(raw.get("tagline") or "")
        text = f"{title} {tagline} {desc} {' '.join(topics)}"
        urls = [u for u in [raw.get("demo_url"), raw.get("repo_url"), raw.get("video_url")] if u]
        repo.upsert_submission(
            PublicSubmission(
                id=sid,
                hackathon_id=hackathon.id,
                title=title,
                tagline=tagline,
                description=desc,
                team_name=raw.get("team_name"),
                urls=urls,
                video_url=raw.get("video_url"),
                repo_url=raw.get("repo_url"),
                selected_tracks=list(raw.get("tracks") or []),
                extracted_topics=topics,
                embedding=embed_text(text),
                first_seen_at=now,
                last_seen_at=now,
                polish_signals={
                    "video": bool(raw.get("video_url")),
                    "repo": bool(raw.get("repo_url")),
                    "live_demo": bool(raw.get("demo_url")),
                },
                metadata={"source_kind": source_kind, "extracted_at": now.isoformat()},
            )
        )
        stored += 1
    return stored


def _parse_devpost_gallery_markdown(markdown: str) -> list[dict[str, Any]]:
    """Best-effort public card parse from a Firecrawl gallery scrape."""
    if not markdown:
        return []
    submissions: list[dict[str, Any]] = []
    # Devpost gallery often uses markdown links: [Title](https://devpost.com/software/...)
    for m in re.finditer(
        r"\[([^\]]{2,120})\]\((https?://(?:[a-z0-9-]+\.)?devpost\.com/software/[^\s\)]+)\)",
        markdown,
        re.I,
    ):
        title = m.group(1).strip()
        url = m.group(2).strip()
        if title.lower() in {"learn more", "view project", "devpost"}:
            continue
        if any(s.get("title") == title for s in submissions):
            continue
        submissions.append(
            {
                "title": title,
                "tagline": "",
                "description": "",
                "demo_url": url,
                "repo_url": None,
                "video_url": None,
                "tracks": [],
                "topics": [],
            }
        )
        if len(submissions) >= 40:
            break
    return submissions


def _submission_response(submissions: list[PublicSubmission]) -> list[dict[str, Any]]:
    return [
        {
            "id": s.id,
            "title": s.title,
            "tagline": s.tagline,
            "tracks": s.selected_tracks,
            "topics": s.extracted_topics,
            "repo_url": s.repo_url,
            "video_url": s.video_url,
            "polish_signals": s.polish_signals,
        }
        for s in submissions
    ]


def _stored_live_submissions(
    repo: Repository, hackathon: Hackathon, raws: list[dict[str, Any]], source_kind: str
) -> list[PublicSubmission]:
    """Return only records identified by this extraction, never older cached records."""
    ids = {
        source_kind[:2] + "-" + hashlib.sha1(
            f"{hackathon.id}:{str(raw.get('title') or '').strip() or f'Submission {i + 1}'}".encode()
        ).hexdigest()[:10]
        for i, raw in enumerate(raws)
        if isinstance(raw, dict)
    }
    return [s for s in repo.list_submissions(hackathon.id) if s.id in ids]


async def extract_submissions_for_hackathon(
    repo: Repository,
    hackathon: Hackathon,
    *,
    page_limit: int | None = None,
    use_live_extraction: bool = True,
) -> dict[str, Any]:
    """Extract/store live public cards, or return explicitly labelled cached cards."""
    if hackathon.source_kind == "demo" or hackathon.verification_status != "verified":
        return {
            "ok": False,
            "hackathon_id": hackathon.id,
            "error": "Hackathon record is demo or unverified; refusing gallery extraction",
            "source_kind": hackathon.source_kind,
            "verification_status": hackathon.verification_status,
        }

    gallery_url = hackathon.public_gallery_url
    source = "cached"
    live_result: dict[str, Any] | None = None
    if use_live_extraction:
        if not _valid_public_url(gallery_url):
            return {
                "ok": False,
                "hackathon_id": hackathon.id,
                "error": "No valid verified public gallery URL is available",
                "source": "none",
            }
        assert gallery_url is not None  # narrowed by _valid_public_url

        # 1) TinyFish agent extraction
        client = TinyFishClient()
        if client.enabled:
            try:
                live_result = await client.extract_gallery(gallery_url, page_limit=page_limit)
            except Exception as exc:  # Client adapters must not make this tool crash.
                logger.warning("TinyFish gallery extraction raised: %s", exc)
                live_result = {"ok": False, "error": f"tinyfish_error: {exc}", "submissions": []}
            if live_result.get("ok"):
                candidate_submissions = live_result.get("submissions")
                raws = [
                    r
                    for r in (candidate_submissions if isinstance(candidate_submissions, list) else [])
                    if isinstance(r, dict)
                ]
                try:
                    _store_raw_submissions(repo, hackathon, raws, source_kind="tinyfish")
                except Exception as exc:  # A malformed third-party card must not crash the tool.
                    logger.warning("TinyFish gallery storage failed: %s", exc)
                    return {
                        "ok": False,
                        "hackathon_id": hackathon.id,
                        "gallery_url": gallery_url,
                        "error": "Live gallery extraction succeeded but storing its public cards failed",
                        "source": "none",
                        "live_extraction": live_result,
                    }
                if raws:
                    stored = _stored_live_submissions(repo, hackathon, raws, "tinyfish")
                    return {
                        "ok": True,
                        "hackathon_id": hackathon.id,
                        "gallery_url": gallery_url,
                        "source": "tinyfish",
                        "count": len(stored),
                        "submissions": _submission_response(stored),
                        "live_extraction": live_result,
                        "guardrail": "Only publicly visible submission data is analyzed; cached data is never labelled live.",
                    }

        # 2) Firecrawl scrape fallback (handles TinyFish timeouts / empty galleries)
        fc = FirecrawlClient()
        scraped: dict[str, Any] | None = None
        if fc.enabled:
            try:
                scraped = await fc.scrape(gallery_url)
            except Exception as exc:  # Includes DNS, malformed endpoint, and transport errors.
                logger.warning("Firecrawl gallery scrape raised: %s", exc)
                scraped = {"ok": False, "error": f"firecrawl_error: {exc}", "markdown": ""}

        md = (scraped or {}).get("markdown") or ""
        parsed = _parse_devpost_gallery_markdown(md) if (scraped or {}).get("ok") else []
        if parsed:
            live_result = {
                "ok": True,
                "url": gallery_url,
                "submissions": parsed,
                "method": "firecrawl_markdown_parse",
                "markdown_len": len(md),
            }
            try:
                _store_raw_submissions(repo, hackathon, parsed, source_kind="firecrawl_gallery")
            except Exception as exc:  # A malformed third-party card must not crash the tool.
                logger.warning("Firecrawl gallery storage failed: %s", exc)
                return {
                    "ok": False,
                    "hackathon_id": hackathon.id,
                    "gallery_url": gallery_url,
                    "error": "Live gallery extraction succeeded but storing its public cards failed",
                    "source": "none",
                    "live_extraction": live_result,
                }
            stored = _stored_live_submissions(repo, hackathon, parsed, "firecrawl_gallery")
            return {
                "ok": True,
                "hackathon_id": hackathon.id,
                "gallery_url": gallery_url,
                "source": "firecrawl_gallery",
                "count": len(stored),
                "submissions": _submission_response(stored),
                "live_extraction": live_result,
                "guardrail": "Only publicly visible submission data is analyzed; cached data is never labelled live.",
            }

        # A completed empty TinyFish result or a successful empty Firecrawl scrape is
        # evidence of an empty public gallery. Do not leak prior cached submissions.
        if (live_result or {}).get("ok") or (scraped or {}).get("ok"):
            return {
                "ok": True,
                "hackathon_id": hackathon.id,
                "gallery_url": gallery_url,
                "source": "live_empty",
                "count": 0,
                "submissions": [],
                "message": "The public gallery was checked live and currently exposes no project cards.",
                "live_extraction": live_result,
                "firecrawl": {"ok": (scraped or {}).get("ok", False), "markdown_len": len(md)},
                "guardrail": "Cached submissions are intentionally omitted from a live empty-gallery result.",
            }

        return {
            "ok": False,
            "hackathon_id": hackathon.id,
            "gallery_url": gallery_url,
            "error": "Live gallery extraction failed (TinyFish + Firecrawl)",
            "source": "none",
            "cached_submission_count": len(repo.list_submissions(hackathon.id)),
            "live_extraction": live_result,
            "firecrawl": {"ok": (scraped or {}).get("ok", False), "markdown_len": len(md)},
        }

    submissions = repo.list_submissions(hackathon.id)
    return {
        "ok": True,
        "hackathon_id": hackathon.id,
        "gallery_url": gallery_url,
        "source": source,
        "count": len(submissions),
        "submissions": _submission_response(submissions),
        "live_extraction": live_result,
        "message": "Returning stored cached submissions; this was not a live extraction."
        if not use_live_extraction
        else None,
        "guardrail": "Only publicly visible submission data is analyzed; cached data is never labelled live.",
    }
