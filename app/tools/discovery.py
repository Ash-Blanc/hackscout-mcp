from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from app.models.hackathon import Hackathon, Track
from app.services.firecrawl_client import FirecrawlClient
from app.services.seed_data import ensure_seed_data
from app.storage.repositories import Repository


def _repo() -> Repository:
    repo = Repository()
    ensure_seed_data(repo)
    return repo


def register(mcp) -> None:
    @mcp.tool
    def search_hackathons(
        query: str = "",
        date_range: str = "upcoming_and_ongoing",
        mode: str = "any",
        geography: str = "any",
        stack: str = "",
        prize_min: int = 0,
    ) -> dict[str, Any]:
        """Search ongoing/upcoming hackathons with optional filters.

        date_range: upcoming | ongoing | upcoming_and_ongoing | all
        mode: online | offline | hybrid | any
        geography: free-text location filter (e.g. 'San Francisco', 'Worldwide')
        stack: comma-separated tech keywords to prefer
        prize_min: minimum total prize USD (0 to ignore)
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
            },
            "hackathons": results,
        }

    @mcp.tool
    def get_hackathon_details(hackathon_id: str) -> dict[str, Any]:
        """Get full normalized metadata for a hackathon by id."""
        repo = _repo()
        h = repo.get_hackathon(hackathon_id)
        if not h:
            return {"ok": False, "error": f"Unknown hackathon_id: {hackathon_id}"}
        return {"ok": True, "hackathon": h.model_dump(mode="json")}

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
        client = FirecrawlClient()
        if not client.enabled:
            return {
                "ok": False,
                "error": "FIRECRAWL_API_KEY not configured",
                "hint": "Set FIRECRAWL_API_KEY in .env to ingest live pages. Seed hackathons remain available.",
                "url": url,
            }

        result = await client.extract_hackathon(url)
        if not result.get("ok"):
            return {"ok": False, "url": url, "error": result.get("error"), "raw": result}

        extracted = result.get("extracted") or {}
        if not isinstance(extracted, dict):
            extracted = {}

        import hashlib

        hid = "web-" + hashlib.sha1(url.encode()).hexdigest()[:10]
        title = extracted.get("title") or url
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
            status="upcoming",
            themes=list(extracted.get("themes") or []),
            prizes=list(extracted.get("prizes") or []),
            eligibility=list(extracted.get("eligibility") or []),
            judging_criteria=list(extracted.get("judging_criteria") or []),
            rules_text=extracted.get("rules_summary") or "",
            public_gallery_url=extracted.get("public_gallery_url"),
            tracks=tracks,
            source_last_checked_at=datetime.now(timezone.utc),
        )
        repo = _repo()
        repo.upsert_hackathon(hackathon)
        return {"ok": True, "hackathon": hackathon.model_dump(mode="json")}
