from __future__ import annotations

from typing import TYPE_CHECKING, Any

from app.services.embeddings import cosine_similarity, embed_text
from app.services.gallery_extraction import extract_submissions_for_hackathon
from app.services.ranking import cluster_submissions

if TYPE_CHECKING:
    from app.agents.runtime import AgentSession


async def run_gallery_intel(session: AgentSession) -> dict[str, Any]:
    """Document-Agent style: deploy into one public gallery and research it."""
    project = session.repo.get_project(session.project_id or "")
    hackathon = session.repo.get_hackathon(session.hackathon_id or "")
    if not project or not hackathon:
        raise ValueError("project_id and hackathon_id must resolve to stored records")

    session.cite("project", project.id, project.title)
    session.cite("hackathon", hackathon.id, hackathon.title)

    session.emit(
        "DISCOVER",
        "discover_public_gallery",
        {"has_gallery": bool(hackathon.public_gallery_url)},
    )
    if not hackathon.public_gallery_url:
        return {
            "executive_summary": (
                f"{hackathon.title} has no known public gallery — "
                "competitor intel is opportunistic, not guaranteed."
            ),
            "has_public_gallery": False,
            "confidence": 0.25,
            "next_actions": ["Rely on winner_coach + fit_strategist instead"],
        }

    session.emit(
        "INDEX",
        "extract_public_submissions",
        {"gallery_url": hackathon.public_gallery_url, "source": "tinyfish_required"},
    )
    extraction = await extract_submissions_for_hackathon(
        session.repo,
        hackathon,
        page_limit=5 if session.is_deep else 2,
        use_live_extraction=True,
    )
    if not extraction.get("ok"):
        session.emit(
            "INDEX",
            "extract_public_submissions",
            {"error": extraction.get("error"), "source": extraction.get("source")},
            status="error",
        )
        return {
            "executive_summary": (
                f"Live gallery extraction for {hackathon.title} is unavailable; "
                "no cached submissions were used as a substitute."
            ),
            "has_public_gallery": False,
            "gallery_url": hackathon.public_gallery_url,
            "extraction": extraction,
            "confidence": 0.0,
            "next_actions": [
                "Resolve the TinyFish extraction error and rerun gallery_intel",
                "Use fit_strategist and winner_coach without live crowding claims",
            ],
        }

    submissions = session.repo.list_submissions(hackathon.id)
    for s in submissions[:12]:
        session.cite("submission", s.id, s.title, "public gallery card")

    session.emit("SEARCH", "cluster_competitor_projects", {"count": len(submissions)})
    clusters = cluster_submissions(submissions) if submissions else []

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
                "topics": s.extracted_topics,
            }
        )
    neighbors.sort(key=lambda n: n["similarity"], reverse=True)
    top_neighbors = neighbors[: 5 if session.is_deep else 3]

    top_sim = top_neighbors[0]["similarity"] if top_neighbors else 0.0
    high = sum(1 for n in neighbors if n["similarity"] >= 0.5)
    crowding = max(0.0, min(1.0, 0.4 * top_sim + 0.08 * high))

    session.emit(
        "SYNTHESIZE",
        "suggest_differentiation_moves",
        {"crowding": crowding, "clusters": len(clusters)},
    )
    crowded_labels = [c["label"] for c in clusters[:3]]
    moves = [
        "Lead with a sharper niche workflow, not a generic AI headline.",
        "Match the gallery polish bar: video + live demo + repo.",
        "Name white space explicitly versus lookalike submissions.",
    ]
    if crowded_labels:
        moves.append(f"Avoid sounding like crowded clusters: {', '.join(crowded_labels)}.")
    if top_neighbors:
        n0 = top_neighbors[0]
        moves.append(
            f"Nearest public peer '{n0['title']}' ({n0['similarity']:.0%}) — differentiate on proof/metrics."
        )

    return {
        "executive_summary": (
            f"Extracted {len(submissions)} submissions from {hackathon.title} public gallery, "
            f"{len(clusters)} clusters, crowding={crowding:.0%}."
        ),
        "has_public_gallery": True,
        "gallery_url": hackathon.public_gallery_url,
        "extraction": {
            "source": extraction.get("source"),
            "run_id": (extraction.get("live_extraction") or {}).get("run_id"),
        },
        "submission_count": len(submissions),
        "clusters": clusters[: 8 if session.is_deep else 4],
        "nearest_competitors": top_neighbors,
        "crowding_score": round(crowding, 4),
        "differentiation_moves": moves,
        "confidence": 0.75 if submissions else 0.45,
        "guardrail": "Public gallery data only.",
        "next_actions": [
            "Rewrite pitch using differentiation_moves",
            "Combine with winner_coach for historical win patterns",
        ],
    }
