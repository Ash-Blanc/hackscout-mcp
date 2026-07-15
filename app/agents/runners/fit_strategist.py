from __future__ import annotations

from typing import TYPE_CHECKING, Any

from app.services.ranking import score_project_against_hackathon

if TYPE_CHECKING:
    from app.agents.runtime import AgentSession


async def run_fit_strategist(session: AgentSession) -> dict[str, Any]:
    project = session.repo.get_project(session.project_id or "")
    hackathon = session.repo.get_hackathon(session.hackathon_id or "")
    if not project or not hackathon:
        raise ValueError("project_id and hackathon_id must resolve to stored records")

    session.cite("project", project.id, project.title)
    session.cite("hackathon", hackathon.id, hackathon.title)

    session.emit("DISCOVER", "extract_rules_and_requirements", {"hackathon_id": hackathon.id})
    submissions = []
    if session.is_deep:
        session.emit("INDEX", "list_submissions", {"hackathon_id": hackathon.id})
        submissions = session.repo.list_submissions(hackathon.id)

    session.emit("SEARCH", "score_project_fit", {"mode": session.mode})
    score = score_project_against_hackathon(project, hackathon, submissions)
    session.repo.upsert_fit_score(score)

    track = None
    if score.track_id:
        track = next((t for t in hackathon.tracks if t.id == score.track_id), None)
        if track:
            session.cite("rule", track.id, track.name, "recommended track")

    go = (
        "go"
        if score.overall_score >= 0.55
        else "maybe"
        if score.overall_score >= 0.4
        else "no-go"
    )

    return {
        "executive_summary": score.explanation,
        "go_no_go": go,
        "overall_score": score.overall_score,
        "dimensions": {
            "theme": score.theme_match_score,
            "stack": score.stack_match_score,
            "feasibility": score.feasibility_score,
            "sponsor": score.sponsor_fit_score,
            "novelty": score.novelty_score,
            "competitive_pressure": score.competitive_pressure_score,
        },
        "recommended_track": track.model_dump(mode="json") if track else None,
        "reasons": score.reasons,
        "risks": score.risks,
        "missing_requirements": score.missing_requirements,
        "pitch_reframing": score.pitch_reframing,
        "rules": {
            "eligibility": hackathon.eligibility,
            "judging_criteria": hackathon.judging_criteria,
            "artifact_requirements": hackathon.artifact_requirements,
        },
        "themes": hackathon.themes,
        "confidence": score.confidence,
        "next_actions": [
            "Run winner_coach for past-edition inspo",
            "Run gallery_intel if a public gallery exists",
        ],
    }
