from __future__ import annotations

from typing import Any

from app.services.apodex_client import ApodexClient
from app.services.ranking import rank_targets, score_project_against_hackathon
from app.services.seed_data import ensure_seed_data
from app.storage.repositories import Repository


def _repo() -> Repository:
    repo = Repository()
    ensure_seed_data(repo)
    return repo


def register(mcp) -> None:
    @mcp.tool
    async def score_project_fit(
        project_id: str,
        hackathon_id: str,
        enrich: bool = False,
    ) -> dict[str, Any]:
        """Score how well a project fits a hackathon with dimension breakdown + explanation.

        Formula: 0.24*theme + 0.18*stack + 0.18*feasibility + 0.16*sponsor_fit
                 + 0.14*novelty + 0.10*competitive_pressure_adjustment
        """
        repo = _repo()
        project = repo.get_project(project_id)
        hackathon = repo.get_hackathon(hackathon_id)
        if not project:
            return {"ok": False, "error": f"Unknown project_id: {project_id}"}
        if not hackathon:
            return {"ok": False, "error": f"Unknown hackathon_id: {hackathon_id}"}

        submissions = repo.list_submissions(hackathon_id)
        score = score_project_against_hackathon(project, hackathon, submissions)
        repo.upsert_fit_score(score)

        enrichment = None
        if enrich:
            client = ApodexClient()
            enrichment = await client.enrich_opportunity(
                project.summary or project.pitch_text,
                hackathon.title,
                hackathon.themes,
            )

        return {
            "ok": True,
            "fit": score.model_dump(mode="json"),
            "enrichment": enrichment,
        }

    @mcp.tool
    def rank_best_targets(project_id: str, top_k: int = 10) -> dict[str, Any]:
        """Rank upcoming/ongoing hackathons for a project with transparent fit scores."""
        repo = _repo()
        project = repo.get_project(project_id)
        if not project:
            return {"ok": False, "error": f"Unknown project_id: {project_id}"}

        hackathons = repo.list_hackathons()
        submissions_by = {
            h.id: repo.list_submissions(h.id) for h in hackathons if h.public_gallery_url
        }
        ranked = rank_targets(project, hackathons, submissions_by, top_k=top_k)
        for s in ranked:
            repo.upsert_fit_score(s)

        return {
            "ok": True,
            "project_id": project_id,
            "project_title": project.title,
            "count": len(ranked),
            "targets": [
                {
                    **s.model_dump(mode="json"),
                    "hackathon_title": (
                        repo.get_hackathon(s.hackathon_id).title
                        if repo.get_hackathon(s.hackathon_id)
                        else s.hackathon_id
                    ),
                    "hackathon_url": (
                        repo.get_hackathon(s.hackathon_id).url
                        if repo.get_hackathon(s.hackathon_id)
                        else None
                    ),
                }
                for s in ranked
            ],
        }

    @mcp.tool
    def suggest_track_strategy(project_id: str, hackathon_id: str) -> dict[str, Any]:
        """Recommend the best track/sponsor challenge and a positioning strategy."""
        repo = _repo()
        project = repo.get_project(project_id)
        hackathon = repo.get_hackathon(hackathon_id)
        if not project:
            return {"ok": False, "error": f"Unknown project_id: {project_id}"}
        if not hackathon:
            return {"ok": False, "error": f"Unknown hackathon_id: {hackathon_id}"}

        submissions = repo.list_submissions(hackathon_id)
        score = score_project_against_hackathon(project, hackathon, submissions)
        repo.upsert_fit_score(score)

        track = None
        if score.track_id:
            track = next((t for t in hackathon.tracks if t.id == score.track_id), None)

        go_no_go = "go" if score.overall_score >= 0.55 else (
            "maybe" if score.overall_score >= 0.4 else "no-go"
        )

        strategy = {
            "recommended_track": track.model_dump(mode="json") if track else None,
            "go_no_go": go_no_go,
            "overall_score": score.overall_score,
            "pitch_reframing": score.pitch_reframing,
            "why": score.reasons,
            "risks": score.risks,
            "missing_requirements": score.missing_requirements,
            "tactics": [
                f"Lead the submission with problem framing aligned to: {', '.join(hackathon.themes[:3]) or 'event themes'}.",
                "Show a polished demo early — judges overweight working artifacts.",
                "Call out sponsor-aligned tech explicitly in the write-up if choosing a sponsored track.",
                "Differentiate from crowded clusters using suggest_differentiation_moves.",
            ],
        }
        return {"ok": True, "project_id": project_id, "hackathon_id": hackathon_id, **strategy}
