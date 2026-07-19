from __future__ import annotations

from typing import TYPE_CHECKING, Any

from app.config import settings
if TYPE_CHECKING:
    from app.agents.runtime import AgentSession


async def run_opportunity_scout(session: AgentSession) -> dict[str, Any]:
    query = (session.extras.get("query") or session.goal or "").strip()
    top_k = int(session.extras.get("top_k") or 5)
    stack = ""
    if session.project_id:
        project = session.repo.get_project(session.project_id)
        if project:
            session.emit("DISCOVER", "load_project", {"project_id": project.id})
            session.cite("project", project.id, project.title, "stack/theme bias")
            stack = ",".join(project.tech_stack[:6])
            if not query:
                query = " ".join(project.novelty_tags[:4] or project.tech_stack[:4])

    session.emit(
        "DISCOVER",
        "search_hackathons",
        {"query": query, "stack": stack, "mode": session.mode},
    )
    hackathons = session.repo.list_hackathons()
    q = query.lower()
    stack_terms = [s.strip().lower() for s in stack.split(",") if s.strip()]

    scored: list[dict[str, Any]] = []
    for h in hackathons:
        if not h.is_live_discoverable(settings.hackscout_verification_max_age_hours):
            continue
        blob = " ".join(
            [h.title, " ".join(h.themes), " ".join(t.name for t in h.tracks)]
        ).lower()
        if q and q not in blob and not any(tok in blob for tok in q.split() if len(tok) > 2):
            # deep mode keeps weak matches; quick drops them
            if not session.is_deep:
                continue
        stack_hits = sum(1 for t in stack_terms if t in blob) if stack_terms else 0
        theme_hits = sum(1 for t in h.themes if t.lower() in (q or blob))
        score = stack_hits * 0.4 + theme_hits * 0.3 + (0.2 if h.status == "ongoing" else 0.1)
        if h.prize_total_usd:
            score += min(0.2, h.prize_total_usd / 200000)
        scored.append(
            {
                "id": h.id,
                "title": h.title,
                "status": h.status,
                "url": h.url,
                "themes": h.themes,
                "prize_total_usd": h.prize_total_usd,
                "score": round(score, 4),
                "has_public_gallery": bool(h.public_gallery_url),
                "trust": {
                    "source_kind": h.source_kind,
                    "verification_status": h.verification_status,
                    "verified_at": h.verified_at.isoformat() if h.verified_at else None,
                },
            }
        )
        session.cite("hackathon", h.id, h.title)

    scored.sort(key=lambda x: x["score"], reverse=True)
    top = scored[:top_k]

    details = []
    if session.is_deep:
        for item in top:
            h = session.repo.get_hackathon(item["id"])
            if not h:
                continue
            session.emit("INDEX", "get_hackathon_details", {"hackathon_id": h.id})
            details.append(
                {
                    "id": h.id,
                    "tracks": [t.name for t in h.tracks],
                    "judging_criteria": h.judging_criteria,
                    "artifact_requirements": h.artifact_requirements,
                    "submission_deadline": h.submission_deadline.isoformat()
                    if h.submission_deadline
                    else None,
                }
            )

    return {
        "executive_summary": (
            f"Found {len(scored)} verified, fresh candidate hackathons"
            + (f" for query '{query}'" if query else "")
            + f"; returning top {len(top)} ({session.mode} mode)."
        ),
        "query": query,
        "candidates": top,
        "details": details,
        "next_actions": [
            "Verify a public event URL with verify_hackathon_url, then ingest it",
            "Pick a verified target hackathon_id and run fit_strategist or submission_advisor",
        ],
        "themes": list({t for c in top for t in c.get("themes") or []})[:8],
        "confidence": 0.7 if top else 0.0,
    }
