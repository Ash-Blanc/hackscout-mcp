from __future__ import annotations

from typing import TYPE_CHECKING, Any

from app.config import settings
from app.agents.runners.fit_strategist import run_fit_strategist
from app.agents.runners.gallery_intel import run_gallery_intel
from app.agents.runners.opportunity_scout import run_opportunity_scout
from app.agents.runners.winner_coach import run_winner_coach
from app.services.ranking import rank_targets

if TYPE_CHECKING:
    from app.agents.runtime import AgentSession


async def run_submission_advisor(session: AgentSession) -> dict[str, Any]:
    """Oracle-style: DISCOVER → FIT → WINNERS → GALLERY → SYNTHESIZE."""
    project = session.repo.get_project(session.project_id or "")
    if not project:
        raise ValueError("Unknown project_id")

    session.cite("project", project.id, project.title)
    top_k = int(session.extras.get("top_k") or (5 if session.is_deep else 3))
    phases: dict[str, Any] = {}

    # Phase 1 — DISCOVER (pick target if not provided)
    target_id = session.hackathon_id
    if not target_id:
        session.emit("DISCOVER", "opportunity_scout.subagent", {"top_k": top_k})
        scout = await run_opportunity_scout(session)
        phases["discover"] = {
            "candidates": scout.get("candidates"),
            "summary": scout.get("executive_summary"),
        }
        if scout.get("candidates"):
            target_id = scout["candidates"][0]["id"]
            session.hackathon_id = target_id
    else:
        session.emit("DISCOVER", "use_provided_hackathon", {"hackathon_id": target_id})
        hackathons = [
            h
            for h in session.repo.list_hackathons()
            if h.is_live_discoverable(settings.hackscout_verification_max_age_hours)
        ]
        subs = {h.id: session.repo.list_submissions(h.id) for h in hackathons}
        ranked = rank_targets(project, hackathons, subs, top_k=top_k)
        phases["discover"] = {
            "provided_target": target_id,
            "alt_targets": [
                {"id": s.hackathon_id, "score": s.overall_score} for s in ranked[:top_k]
            ],
        }

    if not target_id:
        return {
            "executive_summary": "No verified, fresh hackathon candidates are available yet.",
            "target": None,
            "go_no_go": "no-go",
            "overall_score": None,
            "recommended_track": None,
            "submission_plan": {
                "executive_summary": "Verify and ingest a public event page before requesting a submission plan.",
                "positioning": None,
                "checklist": [
                    "Run verify_hackathon_url on the event landing page",
                    "Run ingest_hackathon_url after verification succeeds",
                    "Re-run submission_advisor with the verified hackathon_id",
                ],
                "confidence": 0.0,
            },
            "phases": {"discover": phases.get("discover"), "fit": None, "winners": None, "gallery": None},
            "themes": [],
            "confidence": 0.0,
            "next_actions": [
                "Verify a public event URL",
                "Ingest the verified event page",
            ],
        }

    hackathon = session.repo.get_hackathon(target_id)
    if not hackathon:
        raise ValueError("Could not resolve a target hackathon")
    session.cite("hackathon", hackathon.id, hackathon.title, "selected target")

    # Phase 2 — FIT
    session.emit("FIT", "fit_strategist.subagent", {"hackathon_id": hackathon.id})
    fit = await run_fit_strategist(session)
    phases["fit"] = fit

    # Phase 3 — WINNERS (always in oracle/deep; optional skip in quick if no series)
    run_winners = session.is_deep or session.is_oracle or bool(
        (hackathon.metadata or {}).get("prior_edition_id")
    )
    if run_winners:
        session.emit("WINNERS", "winner_coach.subagent", {"hackathon_id": hackathon.id})
        winners = await run_winner_coach(session)
        phases["winners"] = winners
    else:
        session.emit("WINNERS", "winner_coach.subagent", {"skipped": True}, status="skipped")
        phases["winners"] = None

    # Phase 4 — GALLERY (oracle/deep only when gallery exists)
    if (session.is_deep or session.is_oracle) and hackathon.public_gallery_url:
        session.emit("GALLERY", "gallery_intel.subagent", {"hackathon_id": hackathon.id})
        gallery = await run_gallery_intel(session)
        phases["gallery"] = gallery
    else:
        session.emit(
            "GALLERY",
            "gallery_intel.subagent",
            {
                "skipped": True,
                "reason": "quick mode or no public gallery",
            },
            status="skipped",
        )
        phases["gallery"] = None

    # Phase 5 — SYNTHESIZE
    session.emit("SYNTHESIZE", "compose_submission_plan", {"mode": session.mode})
    plan = _compose_plan(project.title, hackathon.title, phases)

    return {
        "executive_summary": plan["executive_summary"],
        "target": {
            "hackathon_id": hackathon.id,
            "title": hackathon.title,
            "url": hackathon.url,
            "status": hackathon.status,
            "trust": {
                "source_kind": hackathon.source_kind,
                "verification_status": hackathon.verification_status,
                "verified_at": hackathon.verified_at.isoformat() if hackathon.verified_at else None,
            },
        },
        "go_no_go": (phases.get("fit") or {}).get("go_no_go"),
        "overall_score": (phases.get("fit") or {}).get("overall_score"),
        "recommended_track": (phases.get("fit") or {}).get("recommended_track"),
        "submission_plan": plan,
        "phases": {
            "discover": phases.get("discover"),
            "fit": {
                "go_no_go": (phases.get("fit") or {}).get("go_no_go"),
                "overall_score": (phases.get("fit") or {}).get("overall_score"),
                "reasons": (phases.get("fit") or {}).get("reasons"),
                "risks": (phases.get("fit") or {}).get("risks"),
                "missing_requirements": (phases.get("fit") or {}).get(
                    "missing_requirements"
                ),
                "pitch_reframing": (phases.get("fit") or {}).get("pitch_reframing"),
            },
            "winners": {
                "positioning": (phases.get("winners") or {}).get("positioning"),
                "must_ship": (phases.get("winners") or {}).get("must_ship_before_submit"),
                "heavy_inspo_from": (phases.get("winners") or {}).get("heavy_inspo_from"),
                "playbook_steps": (phases.get("winners") or {}).get("playbook_steps"),
            }
            if phases.get("winners")
            else None,
            "gallery": {
                "crowding_score": (phases.get("gallery") or {}).get("crowding_score"),
                "nearest_competitors": (phases.get("gallery") or {}).get(
                    "nearest_competitors"
                ),
                "differentiation_moves": (phases.get("gallery") or {}).get(
                    "differentiation_moves"
                ),
            }
            if phases.get("gallery")
            else None,
        },
        "themes": hackathon.themes,
        "confidence": plan["confidence"],
        "next_actions": plan["checklist"],
    }


def _compose_plan(
    project_title: str, hackathon_title: str, phases: dict[str, Any]
) -> dict[str, Any]:
    fit = phases.get("fit") or {}
    winners = phases.get("winners") or {}
    gallery = phases.get("gallery") or {}

    checklist: list[str] = []
    for item in fit.get("missing_requirements") or []:
        checklist.append(f"Add artifact: {item}")
    for item in winners.get("must_ship_before_submit") or []:
        if f"Add artifact: {item}" not in checklist and item not in checklist:
            checklist.append(f"Ship winner-bar item: {item}")
    for move in (gallery.get("differentiation_moves") or [])[:3]:
        checklist.append(f"Differentiate: {move}")
    if fit.get("recommended_track"):
        track = fit["recommended_track"]
        name = track.get("name") if isinstance(track, dict) else None
        if name:
            checklist.append(f"Submit under track: {name}")
    if winners.get("playbook_steps"):
        checklist.append(f"Follow: {winners['playbook_steps'][0]}")

    go = fit.get("go_no_go", "maybe")
    score = fit.get("overall_score")
    summary = (
        f"{project_title or 'Project'} → {hackathon_title}: {go}"
        + (f" ({score:.0%} fit)" if isinstance(score, (int, float)) else "")
        + ". Combined fit, past-winner patterns, and live gallery signals into one submission plan."
    )

    confidence = 0.55
    if winners and gallery:
        confidence = 0.82
    elif winners or gallery:
        confidence = 0.7
    if go == "no-go":
        confidence = min(confidence, 0.6)

    return {
        "executive_summary": summary,
        "positioning": winners.get("positioning") or fit.get("pitch_reframing"),
        "checklist": checklist[:10],
        "confidence": confidence,
    }
