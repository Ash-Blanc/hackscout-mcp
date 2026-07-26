from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from typing import Any

from app.config import settings
from app.models.hackathon import Hackathon, Track
from app.services.firecrawl_client import FirecrawlClient
from app.services.seed_data import ensure_seed_data
from app.services.tinyfish_client import TinyFishClient
from app.services.url_verification import verify_public_hackathon_url
from app.storage.repositories import Repository


def _repo() -> Repository:
    repo = Repository()
    ensure_seed_data(repo)
    return repo


def _parse_datetime(value: Any) -> datetime | None:
    if isinstance(value, datetime):
        return value
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        return datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        return None


def _status_from_extract(extracted: dict[str, Any]) -> str:
    stated = str(extracted.get("status") or "").lower().strip()
    if stated in {"upcoming", "ongoing", "ended"}:
        return stated

    now = datetime.now(timezone.utc)
    def as_utc(value: datetime | None) -> datetime | None:
        if value and value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value

    start_at = as_utc(_parse_datetime(extracted.get("start_at")))
    end_at = as_utc(_parse_datetime(extracted.get("end_at")))
    deadline = as_utc(_parse_datetime(extracted.get("submission_deadline")))
    if end_at and end_at < now:
        return "ended"
    if start_at and start_at > now:
        return "upcoming"
    if start_at and start_at <= now and (not end_at or end_at >= now):
        return "ongoing"
    if deadline and deadline >= now:
        return "upcoming"
    return "unknown"


def _trust_summary(h: Hackathon) -> dict[str, Any]:
    return {
        "source_kind": h.source_kind,
        "verification_status": h.verification_status,
        "verified_at": h.verified_at.isoformat() if h.verified_at else None,
        "is_live_discoverable": h.is_live_discoverable(
            settings.hackscout_verification_max_age_hours
        ),
    }


def _search_candidates(results: list[Any]) -> list[dict[str, str]]:
    """Normalize only documented TinyFish Search result fields."""
    candidates: list[dict[str, str]] = []
    seen_urls: set[str] = set()
    for result in results:
        if not isinstance(result, dict):
            continue
        url = str(result.get("url") or "").strip()
        if not url or url in seen_urls:
            continue
        seen_urls.add(url)
        candidates.append(
            {
                "url": url,
                "title": str(result.get("title") or "").strip(),
                "snippet": str(result.get("snippet") or "").strip(),
            }
        )
    return candidates


def register(mcp) -> None:
    @mcp.tool
    def search_hackathons(
        query: str = "",
        date_range: str = "upcoming_and_ongoing",
        mode: str = "any",
        geography: str = "any",
        stack: str = "",
        prize_min: int = 0,
        include_demo: bool = False,
    ) -> dict[str, Any]:
        """Search verified, fresh upcoming/ongoing hackathons with optional filters.

        date_range: upcoming | ongoing | upcoming_and_ongoing | all
        mode: online | offline | hybrid | any
        geography: free-text location filter (e.g. 'San Francisco', 'Worldwide')
        stack: comma-separated tech keywords to prefer
        prize_min: minimum total prize USD (0 to ignore)
        include_demo: explicitly include synthetic fixtures for local demos only
        """
        repo = _repo()
        hackathons = repo.list_hackathons()

        allowed_status = {
            "upcoming": {"upcoming"},
            "ongoing": {"ongoing"},
            "upcoming_and_ongoing": {"upcoming", "ongoing"},
            "all": {"upcoming", "ongoing", "ended"},
        }.get(date_range, {"upcoming", "ongoing"})

        stack_terms = [s.strip().lower() for s in stack.split(",") if s.strip()]
        q = query.lower().strip()
        geo = geography.lower().strip()

        results: list[dict[str, Any]] = []
        for h in hackathons:
            if not h.is_live_discoverable(settings.hackscout_verification_max_age_hours) and not (
                include_demo and h.source_kind == "demo"
            ):
                continue
            if h.status not in allowed_status:
                continue
            if mode != "any" and h.online_offline not in {mode, "hybrid"}:
                if not (mode == "hybrid" and h.online_offline in {"online", "offline"}):
                    continue
            if prize_min and (h.prize_total_usd or 0) < prize_min:
                continue

            blob = " ".join(
                [
                    h.title,
                    h.location or "",
                    " ".join(h.themes),
                    " ".join(h.prizes),
                    " ".join(t.name for t in h.tracks),
                ]
            ).lower()

            if q and q not in blob:
                continue
            if geo and geo != "any":
                loc = (h.location or "").lower()
                if geo not in loc and geo not in blob:
                    continue

            stack_boost = 0.0
            if stack_terms:
                hits = sum(1 for t in stack_terms if t in blob)
                stack_boost = hits / len(stack_terms)
                if hits == 0:
                    continue

            results.append(
                {
                    "id": h.id,
                    "title": h.title,
                    "status": h.status,
                    "url": h.url,
                    "mode": h.online_offline,
                    "location": h.location,
                    "themes": h.themes,
                    "prize_total_usd": h.prize_total_usd,
                    "submission_deadline": h.submission_deadline.isoformat()
                    if h.submission_deadline
                    else None,
                    "track_count": len(h.tracks),
                    "has_public_gallery": bool(h.public_gallery_url),
                    "stack_match": round(stack_boost, 3),
                    "host_platform": h.host_platform,
                    "trust": _trust_summary(h),
                }
            )

        results.sort(
            key=lambda r: (r["stack_match"], r["prize_total_usd"] or 0),
            reverse=True,
        )
        return {
            "count": len(results),
            "filters": {
                "query": query,
                "date_range": date_range,
                "mode": mode,
                "geography": geography,
                "stack": stack,
                "prize_min": prize_min,
                "include_demo": include_demo,
            },
            "trust_policy": {
                "live_only": not include_demo,
                "verification_max_age_hours": settings.hackscout_verification_max_age_hours,
            },
            "hackathons": results,
        }

    @mcp.tool
    async def discover_hackathon_urls(query: str, limit: int = 5) -> dict[str, Any]:
        """Discover public event-page URLs with TinyFish Search, then verify each one.

        Search snippets are never presented as events. A candidate appears only after
        its page is fetched and contains hackathon evidence. Ingest a selected URL to
        store normalized metadata and make it eligible for later ranking.
        """
        if not query.strip():
            return {"ok": False, "error": "Provide a non-empty discovery query"}
        if not 1 <= limit <= 10:
            return {"ok": False, "error": "limit must be between 1 and 10"}

        client = TinyFishClient()
        search = await client.search(f"{query.strip()} hackathon", limit=limit)
        if not search.get("ok"):
            return {
                "ok": False,
                "query": query,
                "error": "TinyFish Search failed; no candidates were inferred",
                "search": search,
            }

        candidates = _search_candidates(list(search.get("results") or []))
        checks = await asyncio.gather(
            *(verify_public_hackathon_url(candidate["url"]) for candidate in candidates)
        )
        verified = [
            {**candidate, "verification": verification}
            for candidate, verification in zip(candidates, checks, strict=True)
            if verification.get("ok")
        ]
        rejected = [
            {"url": candidate["url"], "error": verification.get("error")}
            for candidate, verification in zip(candidates, checks, strict=True)
            if not verification.get("ok")
        ]
        return {
            "ok": True,
            "query": query,
            "source": "tinyfish_search",
            "search_endpoint": search.get("endpoint"),
            "discovered_count": len(candidates),
            "verified_count": len(verified),
            "verified_candidates": verified,
            "rejected": rejected,
            "next_action": "Run ingest_hackathon_url on a verified candidate URL to index it.",
        }

    @mcp.tool
    def get_hackathon_details(hackathon_id: str) -> dict[str, Any]:
        """Get full normalized metadata, including source and verification state."""
        repo = _repo()
        h = repo.get_hackathon(hackathon_id)
        if not h:
            return {"ok": False, "error": f"Unknown hackathon_id: {hackathon_id}"}
        return {"ok": True, "hackathon": h.model_dump(mode="json"), "trust": _trust_summary(h)}

    @mcp.tool
    async def verify_hackathon_url(
        url: str,
        hackathon_id: str | None = None,
    ) -> dict[str, Any]:
        """Visit a public URL and require page evidence before trusting it as a hackathon.

        This never infers validity from a URL shape. If hackathon_id names a non-demo
        stored record, its verification state is updated with this result.
        """
        verification = await verify_public_hackathon_url(url)
        repo = _repo()
        if hackathon_id:
            h = repo.get_hackathon(hackathon_id)
            if not h:
                return {"ok": False, "error": f"Unknown hackathon_id: {hackathon_id}", "verification": verification}
            if h.source_kind != "demo":
                h.source_last_checked_at = datetime.now(timezone.utc)
                h.verified_at = _parse_datetime(verification.get("checked_at")) if verification.get("ok") else None
                h.verification_status = "verified" if verification.get("ok") else "failed"
                h.verification = verification
                repo.upsert_hackathon(h)
        return {"ok": bool(verification.get("ok")), "verification": verification}

    @mcp.tool
    def list_tracks(hackathon_id: str) -> dict[str, Any]:
        """List tracks and sponsor challenges for a hackathon."""
        repo = _repo()
        h = repo.get_hackathon(hackathon_id)
        if not h:
            return {"ok": False, "error": f"Unknown hackathon_id: {hackathon_id}"}
        return {
            "ok": True,
            "hackathon_id": hackathon_id,
            "title": h.title,
            "tracks": [t.model_dump(mode="json") for t in h.tracks],
        }

    @mcp.tool
    async def extract_rules_and_requirements(
        hackathon_id: str,
        refresh_from_web: bool = False,
    ) -> dict[str, Any]:
        """Return rules, eligibility, judging criteria, and artifact requirements.

        If refresh_from_web=True and FIRECRAWL_API_KEY is set, scrape the event page
        to enrich stored rules text.
        """
        repo = _repo()
        h = repo.get_hackathon(hackathon_id)
        if not h:
            return {"ok": False, "error": f"Unknown hackathon_id: {hackathon_id}"}

        web_enrichment: dict[str, Any] | None = None
        if refresh_from_web:
            client = FirecrawlClient()
            web_enrichment = await client.extract_hackathon(h.url)
            extracted = (web_enrichment or {}).get("extracted")
            if isinstance(extracted, dict):
                if extracted.get("rules_summary"):
                    h.rules_text = extracted["rules_summary"]
                if extracted.get("judging_criteria"):
                    h.judging_criteria = list(extracted["judging_criteria"])
                if extracted.get("eligibility"):
                    h.eligibility = list(extracted["eligibility"])
                if extracted.get("tracks"):
                    h.tracks = [
                        Track(
                            id=f"{h.id}-{i}",
                            hackathon_id=h.id,
                            name=t.get("name") or f"Track {i}",
                            sponsor=t.get("sponsor"),
                            prize=t.get("prize"),
                            requirements=t.get("requirements") or [],
                            keywords=[],
                        )
                        for i, t in enumerate(extracted["tracks"])
                        if isinstance(t, dict)
                    ]
                h.source_last_checked_at = datetime.now(timezone.utc)
                repo.upsert_hackathon(h)

        return {
            "ok": True,
            "hackathon_id": h.id,
            "title": h.title,
            "rules_text": h.rules_text,
            "eligibility": h.eligibility,
            "judging_criteria": h.judging_criteria,
            "artifact_requirements": h.artifact_requirements,
            "tracks": [t.model_dump(mode="json") for t in h.tracks],
            "web_enrichment": web_enrichment,
        }

    @mcp.tool
    async def ingest_hackathon_url(url: str) -> dict[str, Any]:
        """Ingest a hackathon landing page via Firecrawl and store normalized metadata.

        Requires FIRECRAWL_API_KEY. Without it, returns guidance and does not invent data.
        """
        verification = await verify_public_hackathon_url(url)
        if not verification.get("ok"):
            return {
                "ok": False,
                "url": url,
                "error": "URL could not be verified as a public hackathon page",
                "verification": verification,
            }

        client = FirecrawlClient()
        if not client.enabled:
            return {
                "ok": False,
                "error": "FIRECRAWL_API_KEY not configured",
                "hint": "Set FIRECRAWL_API_KEY in .env to ingest live pages. Seed hackathons remain available.",
                "url": url,
                "verification": verification,
            }

        result = await client.extract_hackathon(url)
        if not result.get("ok"):
            return {"ok": False, "url": url, "error": result.get("error"), "raw": result}

        extracted = result.get("extracted") or {}
        if not isinstance(extracted, dict):
            extracted = {}

        import hashlib

        hid = "web-" + hashlib.sha1(url.encode()).hexdigest()[:10]
        title = str(extracted.get("title") or "").strip()
        if not title:
            return {
                "ok": False,
                "url": url,
                "error": "Extractor returned no event title; refusing to create an ungrounded record",
                "verification": verification,
                "raw": result,
            }
        tracks_raw = extracted.get("tracks") or []
        tracks = [
            Track(
                id=f"{hid}-{i}",
                hackathon_id=hid,
                name=(t.get("name") if isinstance(t, dict) else str(t)) or f"Track {i}",
                sponsor=t.get("sponsor") if isinstance(t, dict) else None,
                prize=t.get("prize") if isinstance(t, dict) else None,
                requirements=(t.get("requirements") or []) if isinstance(t, dict) else [],
                keywords=[],
            )
            for i, t in enumerate(tracks_raw)
        ]
        hackathon = Hackathon(
            id=hid,
            title=title,
            host_platform="web",
            url=url,
            status=_status_from_extract(extracted),
            start_at=_parse_datetime(extracted.get("start_at")),
            end_at=_parse_datetime(extracted.get("end_at")),
            submission_deadline=_parse_datetime(extracted.get("submission_deadline")),
            themes=list(extracted.get("themes") or []),
            prizes=list(extracted.get("prizes") or []),
            eligibility=list(extracted.get("eligibility") or []),
            judging_criteria=list(extracted.get("judging_criteria") or []),
            rules_text=extracted.get("rules_summary") or "",
            public_gallery_url=extracted.get("public_gallery_url"),
            tracks=tracks,
            source_last_checked_at=datetime.now(timezone.utc),
            source_kind="ingested",
            verification_status="verified",
            verified_at=_parse_datetime(verification.get("checked_at")),
            verification=verification,
        )
        repo = _repo()
        repo.upsert_hackathon(hackathon)
        payload = hackathon.model_dump(mode="json")
        return {
            "ok": True,
            "hackathon_id": hackathon.id,
            "hackathon": payload,
        }
