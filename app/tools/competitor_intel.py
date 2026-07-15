from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urlparse

from app.models.submission import PublicSubmission
from app.services.embeddings import cosine_similarity, embed_text
from app.services.ranking import cluster_submissions
from app.services.seed_data import ensure_seed_data
from app.services.tinyfish_client import TinyFishClient
from app.storage.repositories import Repository


def _repo() -> Repository:
    repo = Repository()
    ensure_seed_data(repo)
    return repo


def _resolve_hackathon_id(repo: Repository, hackathon_id_or_url: str) -> str | None:
    if repo.get_hackathon(hackathon_id_or_url):
        return hackathon_id_or_url
    for h in repo.list_hackathons():
        if hackathon_id_or_url.rstrip("/") in {
            h.url.rstrip("/"),
            (h.public_gallery_url or "").rstrip("/"),
        }:
            return h.id
        if hackathon_id_or_url in h.url or (
            h.public_gallery_url and hackathon_id_or_url in h.public_gallery_url
        ):
            return h.id
    return None


def register(mcp) -> None:
    @mcp.tool
    def discover_public_gallery(hackathon_id_or_url: str) -> dict[str, Any]:
        """Find whether a hackathon exposes a public project gallery and return its URL.

        Competitor intelligence only uses intentionally public pages.
        """
        repo = _repo()
        hid = _resolve_hackathon_id(repo, hackathon_id_or_url)
        if hid:
            h = repo.get_hackathon(hid)
            assert h is not None
            return {
                "ok": True,
                "hackathon_id": h.id,
                "title": h.title,
                "has_public_gallery": bool(h.public_gallery_url),
                "public_gallery_url": h.public_gallery_url,
                "note": (
                    "Gallery available for public landscape analysis."
                    if h.public_gallery_url
                    else "No public gallery known for this event — competitor intel is opportunistic."
                ),
            }

        # Treat input as a raw URL
        if hackathon_id_or_url.startswith("http"):
            path = urlparse(hackathon_id_or_url).path.lower()
            looks_like_gallery = any(
                x in path for x in ("gallery", "project-gallery", "buidl", "submissions")
            )
            return {
                "ok": True,
                "hackathon_id": None,
                "has_public_gallery": looks_like_gallery,
                "public_gallery_url": hackathon_id_or_url if looks_like_gallery else None,
                "url": hackathon_id_or_url,
                "note": (
                    "URL looks like a public gallery."
                    if looks_like_gallery
                    else "URL provided but not recognized as a gallery; pass a gallery URL to extract_public_submissions."
                ),
            }

        return {
            "ok": False,
            "error": f"Could not resolve hackathon or gallery: {hackathon_id_or_url}",
        }

    @mcp.tool
    async def extract_public_submissions(
        hackathon_id_or_url: str,
        page_limit: int | None = None,
        use_live_extraction: bool = True,
    ) -> dict[str, Any]:
        """Extract publicly visible submissions for a hackathon gallery.

        Uses TinyFish when TINYFISH_API_KEY is set and use_live_extraction=True;
        otherwise returns stored/seed public submissions. Never bypasses auth.
        """
        repo = _repo()
        hid = _resolve_hackathon_id(repo, hackathon_id_or_url)
        gallery_url = hackathon_id_or_url if hackathon_id_or_url.startswith("http") else None

        if hid:
            h = repo.get_hackathon(hid)
            assert h is not None
            gallery_url = h.public_gallery_url or gallery_url
        else:
            # Create a transient id for raw gallery URLs
            hid = "gallery-" + hashlib.sha1(hackathon_id_or_url.encode()).hexdigest()[:10]

        source = "local"
        live_result: dict[str, Any] | None = None
        if use_live_extraction and gallery_url:
            client = TinyFishClient()
            if client.enabled:
                live_result = await client.extract_gallery(gallery_url, page_limit=page_limit)
                if live_result.get("ok") and live_result.get("submissions"):
                    source = "tinyfish"
                    now = datetime.now(timezone.utc)
                    for i, raw in enumerate(live_result["submissions"]):
                        if not isinstance(raw, dict):
                            continue
                        title = raw.get("title") or f"Submission {i+1}"
                        sid = (
                            "tf-"
                            + hashlib.sha1(f"{hid}:{title}".encode()).hexdigest()[:10]
                        )
                        topics = list(raw.get("topics") or [])
                        desc = raw.get("description") or ""
                        tagline = raw.get("tagline") or ""
                        text = f"{title} {tagline} {desc} {' '.join(topics)}"
                        urls = [
                            u
                            for u in [
                                raw.get("demo_url"),
                                raw.get("repo_url"),
                                raw.get("video_url"),
                            ]
                            if u
                        ]
                        sub = PublicSubmission(
                            id=sid,
                            hackathon_id=hid,
                            title=title,
                            tagline=tagline,
                            description=desc,
                            team_name=raw.get("team_name"),
                            urls=urls,
                            video_url=raw.get("video_url"),
                            repo_url=raw.get("repo_url"),
                            selected_tracks=list(raw.get("tracks") or []),
                            extracted_topics=topics,
                            embedding=embed_text(text),
                            first_seen_at=now,
                            last_seen_at=now,
                            polish_signals={
                                "video": bool(raw.get("video_url")),
                                "repo": bool(raw.get("repo_url")),
                                "live_demo": bool(raw.get("demo_url")),
                            },
                        )
                        repo.upsert_submission(sub)

        submissions = repo.list_submissions(hid)
        return {
            "ok": True,
            "hackathon_id": hid,
            "gallery_url": gallery_url,
            "source": source,
            "count": len(submissions),
            "submissions": [
                {
                    "id": s.id,
                    "title": s.title,
                    "tagline": s.tagline,
                    "tracks": s.selected_tracks,
                    "topics": s.extracted_topics,
                    "repo_url": s.repo_url,
                    "video_url": s.video_url,
                    "polish_signals": s.polish_signals,
                }
                for s in submissions
            ],
            "live_extraction": live_result,
            "guardrail": "Only publicly visible submission data is analyzed.",
        }

    @mcp.tool
    def cluster_competitor_projects(hackathon_id_or_url: str) -> dict[str, Any]:
        """Cluster public submissions by idea similarity and track family."""
        repo = _repo()
        hid = _resolve_hackathon_id(repo, hackathon_id_or_url) or hackathon_id_or_url
        submissions = repo.list_submissions(hid)
        if not submissions:
            return {
                "ok": False,
                "error": "No public submissions stored. Run extract_public_submissions first.",
                "hackathon_id": hid,
            }
        clusters = cluster_submissions(submissions)
        return {
            "ok": True,
            "hackathon_id": hid,
            "submission_count": len(submissions),
            "cluster_count": len(clusters),
            "clusters": clusters,
            "track_saturation": _track_saturation(submissions),
        }

    @mcp.tool
    def find_similar_submissions(
        project_id: str,
        hackathon_id_or_url: str,
        top_k: int = 5,
    ) -> dict[str, Any]:
        """Find nearest public submissions to the user project (similarity neighbors)."""
        repo = _repo()
        project = repo.get_project(project_id)
        if not project:
            return {"ok": False, "error": f"Unknown project_id: {project_id}"}
        hid = _resolve_hackathon_id(repo, hackathon_id_or_url) or hackathon_id_or_url
        submissions = repo.list_submissions(hid)
        if not submissions:
            return {
                "ok": False,
                "error": "No public submissions stored. Run extract_public_submissions first.",
            }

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
            sim = cosine_similarity(pemb, emb)
            neighbors.append(
                {
                    "id": s.id,
                    "title": s.title,
                    "tagline": s.tagline,
                    "similarity": round(sim, 4),
                    "tracks": s.selected_tracks,
                    "topics": s.extracted_topics,
                    "polish_signals": s.polish_signals,
                }
            )
        neighbors.sort(key=lambda n: n["similarity"], reverse=True)
        return {
            "ok": True,
            "project_id": project_id,
            "hackathon_id": hid,
            "neighbors": neighbors[:top_k],
        }

    @mcp.tool
    def score_competitor_crowding(
        project_id: str,
        hackathon_id_or_url: str,
    ) -> dict[str, Any]:
        """Estimate crowding / novelty risk for the project in a public gallery."""
        repo = _repo()
        project = repo.get_project(project_id)
        if not project:
            return {"ok": False, "error": f"Unknown project_id: {project_id}"}
        hid = _resolve_hackathon_id(repo, hackathon_id_or_url) or hackathon_id_or_url
        submissions = repo.list_submissions(hid)
        if not submissions:
            return {
                "ok": True,
                "project_id": project_id,
                "hackathon_id": hid,
                "crowding_score": 0.15,
                "novelty_risk": 0.2,
                "note": "No public submissions visible/stored — crowding unknown; low confidence.",
                "confidence": 0.3,
            }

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

        top = neighbors[0]["similarity"] if neighbors else 0.0
        high = sum(1 for n in neighbors if n["similarity"] >= 0.5)
        crowding = max(0.0, min(1.0, 0.4 * top + 0.08 * high))
        novelty_risk = crowding
        return {
            "ok": True,
            "project_id": project_id,
            "hackathon_id": hid,
            "crowding_score": round(crowding, 4),
            "novelty_risk": round(novelty_risk, 4),
            "similar_count_ge_0_5": high,
            "nearest": neighbors[:3],
            "track_saturation": _track_saturation(submissions),
            "confidence": 0.75,
            "interpretation": (
                "High crowding — reposition framing."
                if crowding >= 0.6
                else "Moderate crowding."
                if crowding >= 0.35
                else "Relatively open white space."
            ),
        }

    @mcp.tool
    def suggest_differentiation_moves(
        project_id: str,
        hackathon_id_or_url: str,
    ) -> dict[str, Any]:
        """Suggest concrete differentiation moves based on public submission landscape."""
        repo = _repo()
        project = repo.get_project(project_id)
        if not project:
            return {"ok": False, "error": f"Unknown project_id: {project_id}"}
        hid = _resolve_hackathon_id(repo, hackathon_id_or_url) or hackathon_id_or_url
        hackathon = repo.get_hackathon(hid)
        submissions = repo.list_submissions(hid)
        clusters = cluster_submissions(submissions) if submissions else []

        pemb = embed_text(
            " ".join([project.title, project.summary, " ".join(project.novelty_tags)])
        )
        nearest = []
        for s in submissions:
            emb = s.embedding or embed_text(f"{s.title} {s.tagline} {s.description}")
            nearest.append((cosine_similarity(pemb, emb), s))
        nearest.sort(key=lambda x: x[0], reverse=True)

        crowded_labels = [c["label"] for c in clusters[:3]]
        moves = [
            "Lead with a sharper niche user + workflow, not a generic 'AI agent' headline.",
            "Ship a crisp 90-second demo video and live URL — polish beats idea novelty in crowded fields.",
            "Name the white-space: state what you deliberately do NOT do versus lookalike projects.",
        ]
        if crowded_labels:
            moves.append(
                f"Avoid blending into crowded clusters around: {', '.join(crowded_labels)}."
            )
        if nearest:
            sim, sub = nearest[0]
            if sim >= 0.45:
                moves.append(
                    f"Nearest public peer is '{sub.title}' ({sim:.0%} similar) — "
                    f"differentiate on evaluation, MCP tool depth, or judge-facing metrics."
                )
        if hackathon and hackathon.tracks:
            unsaturated = _unsaturated_tracks(hackathon.tracks, submissions)
            if unsaturated:
                moves.append(
                    f"Consider under-filled tracks: {', '.join(unsaturated[:3])}."
                )
        if "mcp" in {t.lower() for t in project.tech_stack} or "mcp" in {
            t.lower() for t in project.novelty_tags
        }:
            moves.append(
                "Double down on MCP/tool-protocol depth — many agent demos are shallow wrappers."
            )

        return {
            "ok": True,
            "project_id": project_id,
            "hackathon_id": hid,
            "crowded_clusters": crowded_labels,
            "nearest_competitors": [
                {
                    "title": s.title,
                    "similarity": round(sim, 4),
                    "tagline": s.tagline,
                    "tracks": s.selected_tracks,
                }
                for sim, s in nearest[:3]
            ],
            "differentiation_moves": moves,
            "submission_angle": (
                f"Position {project.title or 'your project'} as the "
                f"{project.problem_space or 'workflow'} intelligence layer with "
                f"measurable judge outcomes, not another generic chatbot."
            ),
            "guardrail": "Based only on publicly visible gallery data.",
        }


def _track_saturation(submissions: list[PublicSubmission]) -> list[dict[str, Any]]:
    from collections import Counter

    c = Counter(t for s in submissions for t in s.selected_tracks)
    total = sum(c.values()) or 1
    return [
        {"track": track, "count": count, "share": round(count / total, 3)}
        for track, count in c.most_common()
    ]


def _unsaturated_tracks(tracks, submissions: list[PublicSubmission]) -> list[str]:
    from collections import Counter

    counts = Counter(t for s in submissions for t in s.selected_tracks)
    ranked = sorted(
        tracks,
        key=lambda t: counts.get(t.name, 0),
    )
    return [t.name for t in ranked if counts.get(t.name, 0) <= 1]
