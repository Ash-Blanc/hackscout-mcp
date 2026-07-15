from __future__ import annotations

from typing import TYPE_CHECKING, Any

from app.services.winner_playbook import (
    build_playbook,
    find_past_related,
    winners_from_submissions,
)

if TYPE_CHECKING:
    from app.agents.runtime import AgentSession


async def run_winner_coach(session: AgentSession) -> dict[str, Any]:
    project = session.repo.get_project(session.project_id or "")
    hackathon = session.repo.get_hackathon(session.hackathon_id or "")
    if not project or not hackathon:
        raise ValueError("project_id and hackathon_id must resolve to stored records")

    session.cite("project", project.id, project.title)
    session.cite("hackathon", hackathon.id, hackathon.title)

    top_k = 5 if session.is_deep else 3
    session.emit(
        "DISCOVER",
        "find_past_editions",
        {"include_similar": True, "top_k": top_k},
    )
    related = find_past_related(
        hackathon,
        session.repo.list_hackathons(),
        include_similar=True,
        top_k=top_k,
    )

    winners_by: dict[str, list] = {}
    for rel in related:
        session.emit(
            "INDEX",
            "list_winning_submissions",
            {
                "hackathon_id": rel["hackathon_id"],
                "relation": rel["relation"],
            },
        )
        wins = winners_from_submissions(
            session.repo.list_submissions(rel["hackathon_id"])
        )
        winners_by[rel["hackathon_id"]] = wins
        session.cite(
            "hackathon",
            rel["hackathon_id"],
            rel["title"],
            rel["relation"],
        )
        for w in wins:
            session.cite("winner", w.id, w.title, w.award or "winner")

    session.emit("SYNTHESIZE", "build_winner_playbook", {"events": len(related)})
    playbook = build_playbook(project, hackathon, related, winners_by)
    strategy = playbook.get("winning_strategy") or {}

    return {
        "executive_summary": strategy.get("executive_summary")
        or "No past winners available yet.",
        "positioning": strategy.get("positioning"),
        "must_ship_before_submit": strategy.get("must_ship_before_submit"),
        "heavy_inspo_from": strategy.get("heavy_inspo_from"),
        "playbook_steps": strategy.get("playbook_steps"),
        "judge_checklist": strategy.get("judge_checklist"),
        "winner_patterns": playbook.get("winner_patterns"),
        "reference_events": [
            {
                "hackathon_id": e["hackathon_id"],
                "title": e["title"],
                "relation": e["relation"],
                "winner_count": len(e.get("winners") or []),
            }
            for e in playbook.get("reference_events") or []
        ],
        "confidence": strategy.get("confidence", 0.4),
        "guardrail": playbook.get("guardrail"),
        "next_actions": [
            "Ship missing artifacts from must_ship_before_submit",
            "Study heavy_inspo_from winners' demo structure",
            "Run gallery_intel for live crowding on this edition",
        ],
    }
