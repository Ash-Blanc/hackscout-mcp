"""Shared live gallery extraction used by MCP tools and scout agents."""

from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from typing import Any

from app.models.hackathon import Hackathon
from app.models.submission import PublicSubmission
from app.services.embeddings import embed_text
from app.services.tinyfish_client import TinyFishClient
from app.storage.repositories import Repository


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
        if not gallery_url:
            return {
                "ok": False,
                "hackathon_id": hackathon.id,
                "error": "No verified public gallery URL is available",
                "source": "none",
            }
        client = TinyFishClient()
        if not client.enabled:
            return {
                "ok": False,
                "hackathon_id": hackathon.id,
                "gallery_url": gallery_url,
                "error": "TINYFISH_API_KEY not configured; refusing to present cached data as live extraction",
                "source": "cached",
                "cached_submission_count": len(repo.list_submissions(hackathon.id)),
            }
        live_result = await client.extract_gallery(gallery_url, page_limit=page_limit)
        if not live_result.get("ok"):
            return {
                "ok": False,
                "hackathon_id": hackathon.id,
                "gallery_url": gallery_url,
                "error": "TinyFish live extraction failed",
                "source": "cached",
                "cached_submission_count": len(repo.list_submissions(hackathon.id)),
                "live_extraction": live_result,
            }

        source = "tinyfish"
        now = datetime.now(timezone.utc)
        for i, raw in enumerate(live_result.get("submissions") or []):
            if not isinstance(raw, dict):
                continue
            title = raw.get("title") or f"Submission {i + 1}"
            sid = "tf-" + hashlib.sha1(f"{hackathon.id}:{title}".encode()).hexdigest()[:10]
            topics = list(raw.get("topics") or [])
            desc = raw.get("description") or ""
            tagline = raw.get("tagline") or ""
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
                    metadata={"source_kind": "tinyfish", "extracted_at": now.isoformat()},
                )
            )

    submissions = repo.list_submissions(hackathon.id)
    return {
        "ok": True,
        "hackathon_id": hackathon.id,
        "gallery_url": gallery_url,
        "source": source,
        "count": len(submissions),
        "submissions": [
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
        ],
        "live_extraction": live_result,
        "guardrail": "Only publicly visible submission data is analyzed; cached data is never labelled live.",
    }
