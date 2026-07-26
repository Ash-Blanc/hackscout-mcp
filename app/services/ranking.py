from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from app.models.hackathon import Hackathon, Track
from app.models.project import ProjectProfile
from app.models.scores import FitScore
from app.models.submission import PublicSubmission
from app.services.embeddings import (
    cosine_similarity,
    embed_text,
    jaccard_overlap,
    keyword_coverage,
    tokenize,
)
from app.services.innovation_metrics import compute_innovation_scores

# overall = w1*theme + w2*stack + w3*feasibility + w4*sponsor
#         + w5*novelty + w6*competitive_pressure_adjustment
#         + w7*innovation_index
WEIGHTS = {
    "theme": 0.20,
    "stack": 0.15,
    "feasibility": 0.15,
    "sponsor": 0.12,
    "novelty": 0.12,
    "competitive": 0.08,
    "innovation_index": 0.18,
}

INNOVATION_SUB_WEIGHTS: dict[str, float] = {
    "judge_attention": 0.18,
    "innovation_density": 0.10,
    "technical_leverage": 0.12,
    "sponsor_resonance": 0.12,
    "competitive_moat": 0.10,
    "delivery_velocity": 0.12,
    "gallery_saturation": 0.08,
    "track_opportunism": 0.06,
    "sponsor_mission_alignment": 0.07,
    "polish_to_promise": 0.05,
}

# Track metadata from event pages is often sparse: Build Week-style scraped tracks
# frequently contain only a display name.  These terms provide a small, explicit
# vocabulary for recognizing developer-facing projects and tracks.
DEVELOPER_TOOL_TERMS = {
    "developer",
    "devops",
    "tooling",
    "tool",
    "tools",
    "mcp",
    "agent",
    "agents",
    "sdk",
    "api",
    "plugin",
    "plugins",
    "security",
    "testing",
    "test",
}
AI_TOOL_TERMS = {"ai", "llm", "openai", "codex", "agent", "agents", "mcp"}


def _compute_innovation_indices(
    project: ProjectProfile,
    hackathon: Hackathon,
    submissions: list[PublicSubmission] | None,
) -> dict[str, float]:
    """Compute per-metric innovation indices for FitScore insertion."""
    raw = compute_innovation_scores(project, hackathon, submissions)
    return {k: v["score"] for k, v in raw["metrics"].items()}


def score_project_against_hackathon(
    project: ProjectProfile,
    hackathon: Hackathon,
    submissions: list[PublicSubmission] | None = None,
    track: Track | None = None,
) -> FitScore:
    submissions = submissions or []
    track = track or _best_track(project, hackathon)

    theme_score = _theme_match(project, hackathon, track)
    stack_score = _stack_alignment(project, hackathon, track)
    feasibility = _feasibility(project, hackathon)
    sponsor_fit = _sponsor_fit(project, hackathon, track)
    novelty, competitive_pressure, nearest = _novelty_and_pressure(
        project, submissions
    )
    competitive_adjustment = 1.0 - competitive_pressure

    # ── Innovation metrics ──
    innovations = _compute_innovation_indices(project, hackathon, submissions)
    innovation_index = sum(
        INNOVATION_SUB_WEIGHTS.get(k, 0.0) * v for k, v in innovations.items()
    )
    innovation_index = max(0.0, min(1.0, innovation_index))

    overall = (
        WEIGHTS["theme"] * theme_score
        + WEIGHTS["stack"] * stack_score
        + WEIGHTS["feasibility"] * feasibility
        + WEIGHTS["sponsor"] * sponsor_fit
        + WEIGHTS["novelty"] * novelty
        + WEIGHTS["competitive"] * competitive_adjustment
        + WEIGHTS["innovation_index"] * innovation_index
    )
    # Weak thematic fit should not rank highly on novelty or innovation alone.
    if theme_score < 0.25:
        overall *= 0.75
    overall = max(0.0, min(1.0, overall))

    reasons = _build_reasons(
        theme_score, stack_score, feasibility, sponsor_fit, novelty, track, hackathon
    )
    risks = _build_risks(project, hackathon, competitive_pressure, nearest)
    missing = _missing_requirements(project, hackathon)
    pitch = _pitch_reframing(project, hackathon, track)

    explanation = (
        f"Fit for '{hackathon.title}' is {overall:.0%}. "
        f"Strongest dimension: {_top_dimension(theme_score, stack_score, feasibility, sponsor_fit, novelty)}. "
        f"Best track: {track.name if track else 'general'}. "
        f"Innovation index: {innovation_index:.0%}."
    )

    return FitScore(
        project_id=project.id,
        hackathon_id=hackathon.id,
        track_id=track.id if track else None,
        overall_score=round(overall, 4),
        theme_match_score=round(theme_score, 4),
        stack_match_score=round(stack_score, 4),
        feasibility_score=round(feasibility, 4),
        novelty_score=round(novelty, 4),
        sponsor_fit_score=round(sponsor_fit, 4),
        competitive_pressure_score=round(competitive_pressure, 4),
        judge_attention_capture=round(innovations.get("judge_attention", 0.0), 4),
        innovation_density=round(innovations.get("innovation_density", 0.0), 4),
        technical_leverage_index=round(innovations.get("technical_leverage", 0.0), 4),
        sponsor_resonance_score=round(innovations.get("sponsor_resonance", 0.0), 4),
        competitive_moat_depth=round(innovations.get("competitive_moat", 0.0), 4),
        delivery_velocity=round(innovations.get("delivery_velocity", 0.0), 4),
        gallery_saturation_index=round(innovations.get("gallery_saturation", 0.0), 4),
        track_opportunism_ratio=round(innovations.get("track_opportunism", 0.0), 4),
        sponsor_mission_alignment=round(innovations.get("sponsor_mission_alignment", 0.0), 4),
        polish_to_promise_ratio=round(innovations.get("polish_to_promise", 0.0), 4),
        innovation_index=round(innovation_index, 4),
        explanation=explanation,
        reasons=reasons,
        risks=risks,
        missing_requirements=missing,
        pitch_reframing=pitch,
        confidence=0.75 if submissions else 0.6,
        metadata={
            "best_track": track.model_dump() if track else None,
            "nearest_competitors": nearest[:3],
            "weights": WEIGHTS,
            "innovation_sub_scores": {k: round(v, 4) for k, v in innovations.items()},
        },
    )


def rank_targets(
    project: ProjectProfile,
    hackathons: list[Hackathon],
    submissions_by_hackathon: dict[str, list[PublicSubmission]] | None = None,
    top_k: int = 10,
) -> list[FitScore]:
    submissions_by_hackathon = submissions_by_hackathon or {}
    scores = [
        score_project_against_hackathon(
            project,
            h,
            submissions_by_hackathon.get(h.id, []),
        )
        for h in hackathons
        if h.status in {"upcoming", "ongoing"}
    ]
    scores.sort(key=lambda s: s.overall_score, reverse=True)
    return scores[:top_k]


def cluster_submissions(
    submissions: list[PublicSubmission],
) -> list[dict]:
    if not submissions:
        return []

    clusters: list[dict] = []
    assigned: set[str] = set()

    for sub in submissions:
        if sub.id in assigned:
            continue
        emb = sub.embedding or embed_text(
            f"{sub.title} {sub.tagline} {sub.description} {' '.join(sub.extracted_topics)}"
        )
        members = [sub]
        assigned.add(sub.id)
        for other in submissions:
            if other.id in assigned:
                continue
            oemb = other.embedding or embed_text(
                f"{other.title} {other.tagline} {other.description}"
            )
            if cosine_similarity(emb, oemb) >= 0.55:
                members.append(other)
                assigned.add(other.id)

        topics = Counterish([t for m in members for t in m.extracted_topics])
        tracks = Counterish([t for m in members for t in m.selected_tracks])
        clusters.append(
            {
                "cluster_id": f"cluster-{len(clusters)+1}",
                "size": len(members),
                "label": topics[0][0] if topics else members[0].title,
                "top_topics": [t for t, _ in topics[:5]],
                "top_tracks": [t for t, _ in tracks[:5]],
                "members": [
                    {
                        "id": m.id,
                        "title": m.title,
                        "tagline": m.tagline,
                        "tracks": m.selected_tracks,
                    }
                    for m in members
                ],
            }
        )

    clusters.sort(key=lambda c: c["size"], reverse=True)
    return clusters


def Counterish(items: list[str]) -> list[tuple[str, int]]:
    from collections import Counter

    return Counter(items).most_common()


def _best_track(project: ProjectProfile, hackathon: Hackathon) -> Track | None:
    if not hackathon.tracks:
        return None
    project_blob = " ".join(
        [
            project.summary,
            project.problem_space,
            " ".join(project.tech_stack),
            " ".join(project.novelty_tags),
            project.pitch_text,
        ]
    )
    project_terms = set(tokenize(project_blob))
    project_terms.update(tokenize(" ".join(project.tech_stack)))
    project_terms.update(tokenize(" ".join(project.novelty_tags)))
    has_developer_tooling = bool(project_terms & DEVELOPER_TOOL_TERMS)

    best: Track | None = None
    best_score = -1.0
    seen_track_names: set[str] = set()
    for track in hackathon.tracks:
        canonical_name = _canonical_track_name(track.name)
        if canonical_name in seen_track_names:
            continue
        seen_track_names.add(canonical_name)

        track_phrases = track.keywords or [track.name]
        track_terms = set(tokenize(" ".join([track.name, *track.keywords])))
        score = keyword_coverage(track_phrases, project_blob)
        score += jaccard_overlap(track.keywords or [], project.tech_stack + project.novelty_tags)
        if has_developer_tooling and track_terms & DEVELOPER_TOOL_TERMS:
            score += 0.5
        if score > best_score:
            best_score = score
            best = track
    return best


def _canonical_track_name(name: str) -> str:
    """Normalize display-only track names for selection-time deduplication."""
    return " ".join(term for term in tokenize(name) if term != "and")


def _theme_match(
    project: ProjectProfile, hackathon: Hackathon, track: Track | None
) -> float:
    blob = " ".join(
        [
            project.title,
            project.summary,
            project.problem_space,
            project.pitch_text,
            " ".join(project.novelty_tags),
            " ".join(project.tech_stack),
        ]
    ).lower()
    project_terms = set(tokenize(blob))
    project_terms |= {t.lower() for t in project.novelty_tags}
    project_terms |= {t.lower() for t in project.tech_stack}

    event_phrases = list(hackathon.themes)
    if track:
        event_phrases.extend(track.keywords or [])
        event_phrases.append(track.name)

    if not event_phrases:
        return 0.4

    phrase_hits = sum(1 for p in event_phrases if p.lower() in blob)
    phrase_score = phrase_hits / max(len(event_phrases), 1)

    event_terms = set()
    for phrase in event_phrases:
        event_terms |= set(tokenize(phrase))
    overlap = jaccard_overlap(project_terms, event_terms)
    coverage = keyword_coverage(list(event_terms), blob)

    score = 0.45 * phrase_score + 0.35 * coverage + 0.20 * overlap
    if phrase_hits or overlap > 0:
        score += 0.08
    track_terms = set(tokenize(" ".join([track.name, *track.keywords]))) if track else set()
    has_developer_tooling = bool(project_terms & DEVELOPER_TOOL_TERMS)
    event_has_ai_or_devtools = bool(event_terms & (AI_TOOL_TERMS | DEVELOPER_TOOL_TERMS))
    if has_developer_tooling and track_terms & DEVELOPER_TOOL_TERMS:
        score += 0.18
        if event_has_ai_or_devtools:
            score += 0.10
    return max(0.0, min(1.0, score))


def _stack_alignment(
    project: ProjectProfile, hackathon: Hackathon, track: Track | None
) -> float:
    stack = {s.lower() for s in project.tech_stack}
    if not stack:
        return 0.35
    desired: set[str] = set()
    for t in hackathon.themes:
        desired.update(tokenize(t))
    if track:
        desired.update(k.lower() for k in track.keywords)
    ai_markers = {"ai", "llm", "ml", "openai", "langchain", "rag", "agent", "mcp"}
    if desired & ai_markers and stack & ai_markers:
        return min(1.0, 0.55 + 0.45 * jaccard_overlap(stack, desired | ai_markers))
    return min(1.0, 0.3 + 0.7 * jaccard_overlap(stack, desired or stack))


def _feasibility(project: ProjectProfile, hackathon: Hackathon) -> float:
    maturity_map = {
        "idea": 0.25,
        "prototype": 0.55,
        "mvp": 0.8,
        "production-ready": 0.95,
        "unknown": 0.45,
    }
    base = maturity_map.get(project.maturity_level, 0.45)
    demo_bonus = 0.15 * project.demo_readiness
    artifact_bonus = min(0.15, 0.05 * len(project.artifacts_available))

    urgency_penalty = 0.0
    if hackathon.submission_deadline:
        deadline = hackathon.submission_deadline
        if deadline.tzinfo is None:
            deadline = deadline.replace(tzinfo=timezone.utc)
        days = (deadline - datetime.now(timezone.utc)).total_seconds() / 86400
        if days < 2 and project.maturity_level in {"idea", "prototype"}:
            urgency_penalty = 0.25
        elif days < 5 and project.maturity_level == "idea":
            urgency_penalty = 0.15

    return max(0.0, min(1.0, base + demo_bonus + artifact_bonus - urgency_penalty))


def _sponsor_fit(
    project: ProjectProfile, hackathon: Hackathon, track: Track | None
) -> float:
    if not track or not track.sponsor:
        return min(0.7, 0.35 + _theme_match(project, hackathon, track) * 0.4)
    blob = " ".join(
        [
            project.summary,
            " ".join(project.tech_stack),
            " ".join(project.model_usage),
            project.pitch_text,
        ]
    )
    req_score = keyword_coverage(track.requirements or track.keywords, blob)
    return max(0.2, min(1.0, 0.4 + 0.6 * req_score))


def _novelty_and_pressure(
    project: ProjectProfile, submissions: list[PublicSubmission] | None
) -> tuple[float, float, list[dict]]:
    submissions = submissions or []
    if not submissions:
        return 0.5, 0.35, []

    project_emb = embed_text(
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
    nearest: list[dict] = []
    for sub in submissions:
        emb = sub.embedding or embed_text(
            f"{sub.title} {sub.tagline} {sub.description}"
        )
        sim = cosine_similarity(project_emb, emb)
        nearest.append(
            {
                "id": sub.id,
                "title": sub.title,
                "similarity": round(sim, 4),
                "tracks": sub.selected_tracks,
            }
        )
    nearest.sort(key=lambda x: x["similarity"], reverse=True)
    top_sim = nearest[0]["similarity"] if nearest else 0.0
    crowded = sum(1 for n in nearest if n["similarity"] >= 0.5)
    pressure = max(0.0, min(1.0, 0.35 * top_sim + 0.1 * crowded))
    novelty = max(0.0, min(1.0, 1.0 - top_sim))
    return novelty, pressure, nearest


def _build_reasons(
    theme: float,
    stack: float,
    feasibility: float,
    sponsor: float,
    novelty: float,
    track: Track | None,
    hackathon: Hackathon,
) -> list[str]:
    reasons: list[str] = []
    if theme >= 0.55:
        reasons.append(f"Strong thematic overlap with {hackathon.title} themes.")
    if stack >= 0.55:
        reasons.append("Tech stack aligns with rewarded or sponsor-favored tools.")
    if feasibility >= 0.65:
        reasons.append("Project maturity supports a credible demo before the deadline.")
    if sponsor >= 0.55 and track and track.sponsor:
        reasons.append(f"Credible framing into {track.sponsor}'s '{track.name}' track.")
    if novelty >= 0.55:
        reasons.append("Idea appears relatively differentiated vs visible public submissions.")
    if track:
        reasons.append(f"Recommended track: {track.name}.")
    if not reasons:
        reasons.append("Moderate overall fit — consider reframing pitch around event themes.")
    return reasons


def _build_risks(
    project: ProjectProfile,
    hackathon: Hackathon,
    pressure: float,
    nearest: list[dict],
) -> list[str]:
    risks: list[str] = []
    if pressure >= 0.55:
        risks.append("Theme cluster looks crowded in the public gallery.")
    if nearest and nearest[0]["similarity"] >= 0.65:
        risks.append(
            f"Nearest public competitor '{nearest[0]['title']}' is highly similar "
            f"({nearest[0]['similarity']:.0%})."
        )
    if project.demo_readiness < 0.4:
        risks.append("Demo readiness is low — judges may undervalue the build.")
    if "video" in {a.lower() for a in hackathon.artifact_requirements} and "video" not in {
        a.lower() for a in project.artifacts_available
    }:
        risks.append("Event expects a video; project profile lacks one.")
    return risks


def _missing_requirements(project: ProjectProfile, hackathon: Hackathon) -> list[str]:
    missing: list[str] = []
    available = {a.lower() for a in project.artifacts_available}
    for req in hackathon.artifact_requirements:
        if req.lower() not in available:
            if not any(req.lower() in a or a in req.lower() for a in available):
                missing.append(req)
    if not project.demo_url and any(
        "demo" in r.lower() for r in hackathon.artifact_requirements
    ):
        missing.append("Live demo URL")
    if not project.repo_url and any(
        "repo" in r.lower() or "github" in r.lower()
        for r in hackathon.artifact_requirements
    ):
        missing.append("Public repository URL")
    return missing


def _pitch_reframing(
    project: ProjectProfile, hackathon: Hackathon, track: Track | None
) -> str:
    track_bit = (
        f" Frame it for the '{track.name}' track"
        + (f" sponsored by {track.sponsor}" if track and track.sponsor else "")
        + "."
        if track
        else ""
    )
    themes = ", ".join(hackathon.themes[:3]) or "the event themes"
    title = project.title or "This project"
    return (
        f"{title} should lead with the problem for {themes}, then show the working demo "
        f"and stack choices that judges at {hackathon.title} reward.{track_bit} "
        f"Close with a clear novelty claim versus crowded 'AI wrapper' submissions."
    )


def _top_dimension(
    theme: float, stack: float, feasibility: float, sponsor: float, novelty: float
) -> str:
    dims = {
        "theme match": theme,
        "stack alignment": stack,
        "feasibility": feasibility,
        "sponsor fit": sponsor,
        "novelty window": novelty,
    }
    return max(dims, key=dims.get)  # type: ignore[call-arg]