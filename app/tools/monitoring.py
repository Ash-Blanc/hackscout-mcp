from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from app.services.seed_data import ensure_seed_data
from app.storage.repositories import Repository


def _repo() -> Repository:
    repo = Repository()
    ensure_seed_data(repo)
    return repo


def _gallery_snapshot(repo: Repository, hackathon_id: str) -> dict[str, Any]:
    submissions = repo.list_submissions(hackathon_id)
    return {
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "submission_ids": sorted(s.id for s in submissions),
        "submission_count": len(submissions),
        "titles": {s.id: s.title for s in submissions},
        "topics": sorted({t for s in submissions for t in s.extracted_topics}),
    }


def register(mcp) -> None:
    @mcp.tool
    def watch_hackathon(hackathon_id: str) -> dict[str, Any]:
        """Add a hackathon to the watchlist and store an initial gallery snapshot."""
        repo = _repo()
        h = repo.get_hackathon(hackathon_id)
        if not h:
            return {"ok": False, "error": f"Unknown hackathon_id: {hackathon_id}"}
        snapshot = _gallery_snapshot(repo, hackathon_id)
        watch = repo.watch_hackathon(hackathon_id, snapshot)
        return {
            "ok": True,
            "watch": watch,
            "hackathon_title": h.title,
            "message": f"Watching {h.title}. Use refresh_gallery_state / diff_competitor_landscape for updates.",
        }

    @mcp.tool
    def refresh_gallery_state(hackathon_id: str) -> dict[str, Any]:
        """Refresh the stored gallery snapshot for a watched (or any) hackathon.

        Note: live re-extraction requires calling extract_public_submissions first
        when TINYFISH_API_KEY is configured.
        """
        repo = _repo()
        h = repo.get_hackathon(hackathon_id)
        if not h:
            return {"ok": False, "error": f"Unknown hackathon_id: {hackathon_id}"}

        previous = repo.get_watch(hackathon_id)
        new_snapshot = _gallery_snapshot(repo, hackathon_id)
        if previous:
            watch = repo.update_watch_snapshot(hackathon_id, new_snapshot)
        else:
            watch = repo.watch_hackathon(hackathon_id, new_snapshot)

        old_ids = set((previous or {}).get("snapshot", {}).get("submission_ids") or [])
        new_ids = set(new_snapshot["submission_ids"])
        return {
            "ok": True,
            "watch": watch,
            "added": sorted(new_ids - old_ids),
            "removed": sorted(old_ids - new_ids),
            "submission_count": new_snapshot["submission_count"],
        }

    @mcp.tool
    def diff_competitor_landscape(
        hackathon_id: str,
        since_timestamp: str | None = None,
    ) -> dict[str, Any]:
        """Diff current public submissions against the last watch snapshot.

        since_timestamp is accepted for API compatibility; MVP diffs against the
        stored watch snapshot (or creates one if missing).
        """
        repo = _repo()
        h = repo.get_hackathon(hackathon_id)
        if not h:
            return {"ok": False, "error": f"Unknown hackathon_id: {hackathon_id}"}

        watch = repo.get_watch(hackathon_id)
        current = _gallery_snapshot(repo, hackathon_id)
        if not watch or not watch.get("snapshot"):
            repo.watch_hackathon(hackathon_id, current)
            return {
                "ok": True,
                "hackathon_id": hackathon_id,
                "baseline_created": True,
                "since_timestamp": since_timestamp,
                "added": [],
                "removed": [],
                "unchanged_count": current["submission_count"],
                "message": "No prior snapshot — baseline created.",
            }

        old = watch["snapshot"]
        old_ids = set(old.get("submission_ids") or [])
        new_ids = set(current["submission_ids"])
        added_ids = sorted(new_ids - old_ids)
        removed_ids = sorted(old_ids - new_ids)
        old_titles = old.get("titles") or {}
        new_titles = current.get("titles") or {}

        return {
            "ok": True,
            "hackathon_id": hackathon_id,
            "since_timestamp": since_timestamp or watch.get("last_refreshed_at"),
            "baseline_at": old.get("captured_at"),
            "current_at": current["captured_at"],
            "added": [{"id": i, "title": new_titles.get(i)} for i in added_ids],
            "removed": [{"id": i, "title": old_titles.get(i)} for i in removed_ids],
            "unchanged_count": len(old_ids & new_ids),
            "topic_delta": {
                "new_topics": sorted(
                    set(current.get("topics") or []) - set(old.get("topics") or [])
                ),
                "gone_topics": sorted(
                    set(old.get("topics") or []) - set(current.get("topics") or [])
                ),
            },
        }

    @mcp.tool
    def alert_submission_opportunity_changes(project_id: str) -> dict[str, Any]:
        """Check watched hackathons for landscape changes that may affect a project.

        Returns go/no-go style alerts when crowding or gallery composition shifts.
        """
        repo = _repo()
        project = repo.get_project(project_id)
        if not project:
            return {"ok": False, "error": f"Unknown project_id: {project_id}"}

        watches = repo.list_watches()
        if not watches:
            return {
                "ok": True,
                "project_id": project_id,
                "alerts": [],
                "message": "No hackathons on the watchlist. Call watch_hackathon first.",
            }

        from app.services.ranking import score_project_against_hackathon

        alerts: list[dict[str, Any]] = []
        for watch in watches:
            hid = watch["hackathon_id"]
            h = repo.get_hackathon(hid)
            if not h:
                continue
            submissions = repo.list_submissions(hid)
            score = score_project_against_hackathon(project, h, submissions)
            snap = watch.get("snapshot") or {}
            current_count = len(submissions)
            prior_count = snap.get("submission_count")
            delta = None if prior_count is None else current_count - prior_count

            level = "info"
            if score.competitive_pressure_score >= 0.6:
                level = "warning"
            if score.overall_score < 0.4:
                level = "critical"

            alerts.append(
                {
                    "hackathon_id": hid,
                    "title": h.title,
                    "level": level,
                    "overall_score": score.overall_score,
                    "competitive_pressure": score.competitive_pressure_score,
                    "gallery_delta": delta,
                    "go_no_go": (
                        "go"
                        if score.overall_score >= 0.55
                        else "maybe"
                        if score.overall_score >= 0.4
                        else "no-go"
                    ),
                    "summary": score.explanation,
                    "top_risks": score.risks[:2],
                }
            )

        alerts.sort(key=lambda a: a["overall_score"], reverse=True)
        return {
            "ok": True,
            "project_id": project_id,
            "watched_count": len(watches),
            "alerts": alerts,
        }
