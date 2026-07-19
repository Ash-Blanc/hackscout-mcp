"""HackScout domain tools for Agno agents.

These wrap the same storage/services used by atomic MCP tools so Agno agents
call real HackScout capabilities instead of inventing data.
"""

from __future__ import annotations

import json
from typing import Any

from agno.run import RunContext
from agno.tools import tool

from app.config import settings
from app.services.embeddings import cosine_similarity, embed_text
from app.services.ranking import (
    cluster_submissions,
    rank_targets,
    score_project_against_hackathon,
)
from app.services.seed_data import ensure_seed_data
from app.services.winner_playbook import (
    build_playbook,
    find_past_related,
    winners_from_submissions,
)
from app.storage.repositories import Repository


def _repo(run_context: RunContext) -> Repository:
    deps = run_context.dependencies or {}
    repo = deps.get("repo")
    if isinstance(repo, Repository):
        return repo
    repo = Repository()
    ensure_seed_data(repo)
    return repo


def _json(data: Any) -> str:
    return json.dumps(data, default=str)


@tool
def tool_search_hackathons(
    run_context: RunContext,
    query: str = "",
    stack: str = "",
    top_k: int = 5,
) -> str:
    """Search ongoing/upcoming hackathons. Prefer stack keywords from the project."""
    repo = _repo(run_context)
    ensure_seed_data(repo)
    q = query.lower().strip()
    stack_terms = [s.strip().lower() for s in stack.split(",") if s.strip()]
    scored: list[dict[str, Any]] = []
    for h in repo.list_hackathons():
        if not h.is_live_discoverable(settings.hackscout_verification_max_age_hours):
            continue
        blob = " ".join(
            [h.title, " ".join(h.themes), " ".join(t.name for t in h.tracks)]
        ).lower()
        if q and q not in blob and not any(tok in blob for tok in q.split() if len(tok) > 2):
            continue
        stack_hits = sum(1 for t in stack_terms if t in blob) if stack_terms else 0
        score = stack_hits * 0.5 + (0.2 if h.status == "ongoing" else 0.1)
        scored.append(
            {
                "id": h.id,
                "title": h.title,
                "status": h.status,
                "themes": h.themes,
                "url": h.url,
                "prize_total_usd": h.prize_total_usd,
                "has_public_gallery": bool(h.public_gallery_url),
                "trust": {
                    "source_kind": h.source_kind,
                    "verification_status": h.verification_status,
                    "verified_at": h.verified_at.isoformat() if h.verified_at else None,
                },
                "score": round(score, 4),
            }
        )
    scored.sort(key=lambda x: x["score"], reverse=True)
    return _json({"count": len(scored), "hackathons": scored[:top_k]})


@tool
def tool_get_hackathon(run_context: RunContext, hackathon_id: str) -> str:
    """Get full hackathon metadata including tracks, rules, and judging criteria."""
    repo = _repo(run_context)
    h = repo.get_hackathon(hackathon_id)
    if not h:
        return _json({"ok": False, "error": f"Unknown hackathon_id: {hackathon_id}"})
    return _json({"ok": True, "hackathon": h.model_dump(mode="json")})


@tool
def tool_get_project(run_context: RunContext, project_id: str) -> str:
    """Load a stored ProjectProfile by id."""
    repo = _repo(run_context)
    p = repo.get_project(project_id)
    if not p:
        return _json({"ok": False, "error": f"Unknown project_id: {project_id}"})
    return _json({"ok": True, "project": p.model_dump(mode="json")})


@tool
def tool_score_fit(
    run_context: RunContext, project_id: str, hackathon_id: str
) -> str:
    """Score project-to-hackathon fit with dimension breakdown and track recommendation."""
    repo = _repo(run_context)
    project = repo.get_project(project_id)
    hackathon = repo.get_hackathon(hackathon_id)
    if not project or not hackathon:
        return _json({"ok": False, "error": "Unknown project_id or hackathon_id"})
    submissions = repo.list_submissions(hackathon_id)
    score = score_project_against_hackathon(project, hackathon, submissions)
    repo.upsert_fit_score(score)
    return _json({"ok": True, "fit": score.model_dump(mode="json")})


@tool
def tool_rank_targets(
    run_context: RunContext, project_id: str, top_k: int = 5
) -> str:
    """Rank best hackathon targets for a project."""
    repo = _repo(run_context)
    project = repo.get_project(project_id)
    if not project:
        return _json({"ok": False, "error": f"Unknown project_id: {project_id}"})
    hackathons = repo.list_hackathons()
    subs = {h.id: repo.list_submissions(h.id) for h in hackathons}
    ranked = rank_targets(project, hackathons, subs, top_k=top_k)
    return _json(
        {
            "ok": True,
            "targets": [
                {
                    "hackathon_id": s.hackathon_id,
                    "overall_score": s.overall_score,
                    "track_id": s.track_id,
                    "explanation": s.explanation,
                    "title": (
                        repo.get_hackathon(s.hackathon_id).title
                        if repo.get_hackathon(s.hackathon_id)
                        else s.hackathon_id
                    ),
                }
                for s in ranked
            ],
        }
    )


@tool
def tool_find_past_editions(
    run_context: RunContext, hackathon_id: str, top_k: int = 5
) -> str:
    """Find past editions and similar ended hackathons for winner research."""
    repo = _repo(run_context)
    target = repo.get_hackathon(hackathon_id)
    if not target:
        return _json({"ok": False, "error": f"Unknown hackathon_id: {hackathon_id}"})
    related = find_past_related(
        target, repo.list_hackathons(), include_similar=True, top_k=top_k
    )
    return _json({"ok": True, "related": related})


@tool
def tool_list_winners(run_context: RunContext, hackathon_id: str) -> str:
    """List publicly announced winning submissions for a hackathon (prefer ended editions)."""
    repo = _repo(run_context)
    h = repo.get_hackathon(hackathon_id)
    if not h:
        return _json({"ok": False, "error": f"Unknown hackathon_id: {hackathon_id}"})
    winners = winners_from_submissions(repo.list_submissions(hackathon_id))
    return _json(
        {
            "ok": True,
            "hackathon_id": hackathon_id,
            "title": h.title,
            "winners": [
                {
                    "id": w.id,
                    "title": w.title,
                    "award": w.award,
                    "placement": w.placement,
                    "tagline": w.tagline,
                    "win_signals": w.win_signals,
                    "tracks": w.selected_tracks,
                    "polish_signals": w.polish_signals,
                    "repo_url": w.repo_url,
                    "video_url": w.video_url,
                }
                for w in winners
            ],
        }
    )


@tool
def tool_build_winner_playbook(
    run_context: RunContext, project_id: str, hackathon_id: str
) -> str:
    """Build a Winner Playbook from past editions / similar winners for this project+event."""
    repo = _repo(run_context)
    project = repo.get_project(project_id)
    hackathon = repo.get_hackathon(hackathon_id)
    if not project or not hackathon:
        return _json({"ok": False, "error": "Unknown project_id or hackathon_id"})
    related = find_past_related(
        hackathon, repo.list_hackathons(), include_similar=True, top_k=5
    )
    winners_by = {
        r["hackathon_id"]: winners_from_submissions(
            repo.list_submissions(r["hackathon_id"])
        )
        for r in related
    }
    playbook = build_playbook(project, hackathon, related, winners_by)
    return _json({"ok": True, "playbook": playbook})


@tool
def tool_gallery_intel(
    run_context: RunContext, project_id: str, hackathon_id: str
) -> str:
    """Analyze a public gallery: clusters, nearest competitors, crowding, differentiation moves."""
    repo = _repo(run_context)
    project = repo.get_project(project_id)
    hackathon = repo.get_hackathon(hackathon_id)
    if not project or not hackathon:
        return _json({"ok": False, "error": "Unknown project_id or hackathon_id"})
    if not hackathon.public_gallery_url:
        return _json(
            {
                "ok": True,
                "has_public_gallery": False,
                "note": "No public gallery — competitor intel unavailable",
            }
        )
    submissions = repo.list_submissions(hackathon_id)
    clusters = cluster_submissions(submissions)
    pemb = embed_text(
        " ".join(
            [
                project.title,
                project.summary,
                project.problem_space,
                " ".join(project.novelty_tags),
                project.pitch_text,
            ]
        )
    )
    neighbors = []
    for s in submissions:
        emb = s.embedding or embed_text(f"{s.title} {s.tagline} {s.description}")
        neighbors.append(
            {
                "id": s.id,
                "title": s.title,
                "similarity": round(cosine_similarity(pemb, emb), 4),
                "tracks": s.selected_tracks,
            }
        )
    neighbors.sort(key=lambda n: n["similarity"], reverse=True)
    top = neighbors[:5]
    top_sim = top[0]["similarity"] if top else 0.0
    high = sum(1 for n in neighbors if n["similarity"] >= 0.5)
    crowding = max(0.0, min(1.0, 0.4 * top_sim + 0.08 * high))
    moves = [
        "Lead with a sharper niche workflow, not a generic AI headline.",
        "Match gallery polish: video + live demo + repo.",
        "Name white space vs lookalike submissions.",
    ]
    if top:
        moves.append(
            f"Nearest peer '{top[0]['title']}' ({top[0]['similarity']:.0%}) — differentiate on proof."
        )
    return _json(
        {
            "ok": True,
            "has_public_gallery": True,
            "gallery_url": hackathon.public_gallery_url,
            "submission_count": len(submissions),
            "clusters": clusters[:6],
            "nearest_competitors": top,
            "crowding_score": round(crowding, 4),
            "differentiation_moves": moves,
        }
    )


# Tool bundles per specialized agent (scoped like Nia / Agno member roles)
OPPORTUNITY_TOOLS = [tool_search_hackathons, tool_get_hackathon, tool_get_project]
FIT_TOOLS = [tool_get_project, tool_get_hackathon, tool_score_fit]
GALLERY_TOOLS = [tool_get_project, tool_get_hackathon, tool_gallery_intel]
WINNER_TOOLS = [
    tool_get_project,
    tool_get_hackathon,
    tool_find_past_editions,
    tool_list_winners,
    tool_build_winner_playbook,
]
ADVISOR_LEADER_TOOLS = [tool_rank_targets, tool_get_project]
