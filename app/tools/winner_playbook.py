from __future__ import annotations

from typing import Any

from app.services.seed_data import ensure_seed_data
from app.services.winner_playbook import (
    build_playbook,
    find_past_related,
    winners_from_submissions,
)
from app.storage.repositories import Repository


def _repo() -> Repository:
    repo = Repository()
    ensure_seed_data(repo)
    return repo


def register(mcp) -> None:
    @mcp.tool
    def find_past_editions(
        hackathon_id: str,
        include_similar: bool = True,
        top_k: int = 5,
    ) -> dict[str, Any]:
        """Find past editions of this hackathon series and/or very similar ended events.

        Past editions share series_id. Similar events match themes/judging closely.
        Use results with list_winning_submissions and build_winner_playbook.
        """
        repo = _repo()
        target = repo.get_hackathon(hackathon_id)
        if not target:
            return {"ok": False, "error": f"Unknown hackathon_id: {hackathon_id}"}

        related = find_past_related(
            target,
            repo.list_hackathons(),
            include_similar=include_similar,
            top_k=top_k,
        )
        return {
            "ok": True,
            "hackathon_id": hackathon_id,
            "title": target.title,
            "series_id": (target.metadata or {}).get("series_id"),
            "count": len(related),
            "related": related,
        }

    @mcp.tool
    def list_winning_submissions(hackathon_id: str) -> dict[str, Any]:
        """List publicly announced winners / awarded submissions for a hackathon.

        Prefer past (ended) editions. Returns award, placement, win_signals, and links.
        """
        repo = _repo()
        h = repo.get_hackathon(hackathon_id)
        if not h:
            return {"ok": False, "error": f"Unknown hackathon_id: {hackathon_id}"}

        winners = winners_from_submissions(repo.list_submissions(hackathon_id))
        return {
            "ok": True,
            "hackathon_id": hackathon_id,
            "title": h.title,
            "status": h.status,
            "winners_announced": bool((h.metadata or {}).get("winners_announced"))
            or h.status == "ended",
            "count": len(winners),
            "winners": [
                {
                    "id": w.id,
                    "title": w.title,
                    "tagline": w.tagline,
                    "description": w.description,
                    "award": w.award,
                    "placement": w.placement,
                    "tracks": w.selected_tracks,
                    "topics": w.extracted_topics,
                    "win_signals": w.win_signals,
                    "judge_notes": w.judge_notes,
                    "polish_signals": w.polish_signals,
                    "repo_url": w.repo_url,
                    "video_url": w.video_url,
                    "urls": w.urls,
                    "sponsor_mentions": w.sponsor_mentions,
                }
                for w in winners
            ],
            "guardrail": "Public winner announcements / public galleries only.",
        }

    @mcp.tool
    def build_winner_playbook(
        project_id: str,
        hackathon_id: str,
        include_similar: bool = True,
        top_k_events: int = 5,
    ) -> dict[str, Any]:
        """Build a winning strategy from past editions and similar hackathon winners.

        Finds related ended hackathons, mines their winning submissions for patterns
        (polish bar, tracks, win signals), maps those to the current project, and
        returns a concrete playbook: positioning, must-ship artifacts, heavy inspo
        moves from nearest past winners, and a judge checklist.

        This is inspiration/strategy — adapt patterns; do not copy code or brands.
        """
        repo = _repo()
        project = repo.get_project(project_id)
        target = repo.get_hackathon(hackathon_id)
        if not project:
            return {"ok": False, "error": f"Unknown project_id: {project_id}"}
        if not target:
            return {"ok": False, "error": f"Unknown hackathon_id: {hackathon_id}"}

        related = find_past_related(
            target,
            repo.list_hackathons(),
            include_similar=include_similar,
            top_k=top_k_events,
        )
        winners_by: dict[str, list] = {}
        for rel in related:
            winners_by[rel["hackathon_id"]] = winners_from_submissions(
                repo.list_submissions(rel["hackathon_id"])
            )

        # If target itself is ended and has winners, include it
        own_winners = winners_from_submissions(repo.list_submissions(hackathon_id))
        if own_winners and not any(r["hackathon_id"] == hackathon_id for r in related):
            related.insert(
                0,
                {
                    "hackathon_id": hackathon_id,
                    "title": target.title,
                    "relation": "same_event",
                    "similarity": 1.0,
                    "series_id": (target.metadata or {}).get("series_id"),
                    "edition_year": (target.metadata or {}).get("edition_year"),
                    "url": target.url,
                    "themes": target.themes,
                    "judging_criteria": target.judging_criteria,
                    "has_public_gallery": bool(target.public_gallery_url),
                },
            )
            winners_by[hackathon_id] = own_winners

        playbook = build_playbook(project, target, related, winners_by)
        if playbook["winner_patterns"]["winner_count"] == 0:
            return {
                "ok": True,
                "partial": True,
                "message": (
                    "No past winners indexed for related events yet. "
                    "Try find_past_editions, or ingest a past gallery when APIs are configured."
                ),
                **playbook,
            }
        return {"ok": True, "partial": False, **playbook}
