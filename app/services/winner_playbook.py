from __future__ import annotations

from collections import Counter
from typing import Any

from app.models.hackathon import Hackathon
from app.models.project import ProjectProfile
from app.models.submission import PublicSubmission
from app.services.embeddings import cosine_similarity, embed_text, jaccard_overlap


def hackathon_similarity(a: Hackathon, b: Hackathon) -> float:
    """Score how related two hackathons are (series + theme/stack overlap)."""
    meta_a = a.metadata or {}
    meta_b = b.metadata or {}
    if meta_a.get("series_id") and meta_a.get("series_id") == meta_b.get("series_id"):
        return 1.0

    theme_score = jaccard_overlap(a.themes, b.themes)
    criteria_score = jaccard_overlap(a.judging_criteria, b.judging_criteria)
    platform_bonus = 0.1 if a.host_platform == b.host_platform else 0.0
    mode_bonus = 0.05 if a.online_offline == b.online_offline else 0.0

    a_blob = " ".join(a.themes + [t.name for t in a.tracks] + a.judging_criteria)
    b_blob = " ".join(b.themes + [t.name for t in b.tracks] + b.judging_criteria)
    emb = cosine_similarity(embed_text(a_blob), embed_text(b_blob))

    return max(
        0.0,
        min(1.0, 0.45 * theme_score + 0.2 * criteria_score + 0.2 * emb + platform_bonus + mode_bonus),
    )


def find_past_related(
    target: Hackathon,
    catalog: list[Hackathon],
    *,
    include_similar: bool = True,
    min_similarity: float = 0.35,
    top_k: int = 5,
) -> list[dict[str, Any]]:
    """Find past editions (same series) and optionally thematically similar ended events."""
    series_id = (target.metadata or {}).get("series_id")
    results: list[dict[str, Any]] = []

    for h in catalog:
        if h.id == target.id:
            continue
        if h.status != "ended":
            continue

        relation = "similar"
        sim = hackathon_similarity(target, h)
        h_series = (h.metadata or {}).get("series_id")
        if series_id and h_series == series_id:
            relation = "past_edition"
            sim = 1.0
        elif (h.metadata or {}).get("next_edition_id") == target.id:
            relation = "past_edition"
            sim = 1.0
        elif not include_similar:
            continue
        elif sim < min_similarity:
            continue

        results.append(
            {
                "hackathon_id": h.id,
                "title": h.title,
                "relation": relation,
                "similarity": round(sim, 4),
                "series_id": h_series,
                "edition_year": (h.metadata or {}).get("edition_year"),
                "url": h.url,
                "themes": h.themes,
                "judging_criteria": h.judging_criteria,
                "has_public_gallery": bool(h.public_gallery_url),
            }
        )

    results.sort(
        key=lambda r: (0 if r["relation"] == "past_edition" else 1, -r["similarity"])
    )
    return results[:top_k]


def winners_from_submissions(submissions: list[PublicSubmission]) -> list[PublicSubmission]:
    winners = [s for s in submissions if s.is_winner or s.award or s.placement]
    winners.sort(key=lambda s: (s.placement or 99, s.title))
    return winners


def extract_winner_patterns(winners: list[PublicSubmission]) -> dict[str, Any]:
    if not winners:
        return {
            "winner_count": 0,
            "common_topics": [],
            "common_tracks": [],
            "polish_rates": {},
            "recurring_win_signals": [],
            "sponsor_mentions": [],
        }

    topics = Counter(t for w in winners for t in w.extracted_topics)
    tracks = Counter(t for w in winners for t in w.selected_tracks)
    signals = Counter(s for w in winners for s in w.win_signals)
    sponsors = Counter(s for w in winners for s in w.sponsor_mentions)

    polish_keys = {"video", "repo", "live_demo", "landing_page"}
    polish_rates: dict[str, float] = {}
    for key in polish_keys:
        hits = sum(1 for w in winners if w.polish_signals.get(key))
        polish_rates[key] = round(hits / len(winners), 3)

    return {
        "winner_count": len(winners),
        "common_topics": [t for t, _ in topics.most_common(8)],
        "common_tracks": [t for t, _ in tracks.most_common(6)],
        "polish_rates": polish_rates,
        "recurring_win_signals": [s for s, _ in signals.most_common(8)],
        "sponsor_mentions": [s for s, _ in sponsors.most_common(5)],
    }


def map_patterns_to_project(
    project: ProjectProfile,
    patterns: dict[str, Any],
    winners: list[PublicSubmission],
) -> dict[str, Any]:
    """Compare the user project against what past winners tended to do."""
    project_topics = set(t.lower() for t in project.novelty_tags + project.tech_stack)
    project_topics |= set(project.problem_space.lower().split())
    common = [t for t in patterns.get("common_topics", []) if t.lower() in " ".join(project_topics) or t.lower() in (project.summary + project.pitch_text).lower()]
    missing_topics = [t for t in patterns.get("common_topics", [])[:5] if t not in common]

    available = {a.lower() for a in project.artifacts_available}
    polish_gaps = []
    for key, rate in (patterns.get("polish_rates") or {}).items():
        if rate >= 0.6:
            label = {
                "video": "demo video",
                "repo": "github repo",
                "live_demo": "live demo",
                "landing_page": "landing page",
            }.get(key, key)
            if key == "video" and "demo video" not in available and "video" not in available:
                polish_gaps.append(label)
            elif key == "repo" and "github repo" not in available and "repo" not in available:
                polish_gaps.append(label)
            elif key == "live_demo" and "live demo" not in available and not project.demo_url:
                polish_gaps.append(label)

    # Nearest past winners for "heavy inspo"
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
    nearest = []
    for w in winners:
        emb = w.embedding or embed_text(f"{w.title} {w.tagline} {w.description}")
        nearest.append(
            {
                "id": w.id,
                "title": w.title,
                "award": w.award,
                "placement": w.placement,
                "hackathon_id": w.hackathon_id,
                "similarity": round(cosine_similarity(pemb, emb), 4),
                "tagline": w.tagline,
                "win_signals": w.win_signals,
                "steal_these": _steal_these(project, w),
            }
        )
    nearest.sort(key=lambda n: n["similarity"], reverse=True)

    return {
        "aligned_winner_topics": common,
        "gap_topics_vs_winners": missing_topics,
        "polish_gaps_vs_winners": polish_gaps,
        "nearest_past_winners": nearest[:5],
    }


def build_playbook(
    project: ProjectProfile,
    target: Hackathon,
    related: list[dict[str, Any]],
    winners_by_hackathon: dict[str, list[PublicSubmission]],
) -> dict[str, Any]:
    all_winners: list[PublicSubmission] = []
    sources: list[dict[str, Any]] = []
    for rel in related:
        wins = winners_by_hackathon.get(rel["hackathon_id"], [])
        if not wins:
            continue
        all_winners.extend(wins)
        sources.append(
            {
                **rel,
                "winners": [_winner_card(w) for w in wins],
            }
        )

    patterns = extract_winner_patterns(all_winners)
    mapping = map_patterns_to_project(project, patterns, all_winners)
    strategy = _synthesize_strategy(project, target, patterns, mapping, sources)

    return {
        "project_id": project.id,
        "target_hackathon_id": target.id,
        "target_title": target.title,
        "reference_events": sources,
        "winner_patterns": patterns,
        "project_vs_winners": mapping,
        "winning_strategy": strategy,
        "guardrail": (
            "Inspiration from publicly announced winners / public galleries only. "
            "Do not copy code or brand assets; adapt patterns to your own product."
        ),
    }


def _winner_card(w: PublicSubmission) -> dict[str, Any]:
    return {
        "id": w.id,
        "title": w.title,
        "tagline": w.tagline,
        "award": w.award,
        "placement": w.placement,
        "tracks": w.selected_tracks,
        "topics": w.extracted_topics,
        "win_signals": w.win_signals,
        "judge_notes": w.judge_notes,
        "polish_signals": w.polish_signals,
        "repo_url": w.repo_url,
        "video_url": w.video_url,
        "urls": w.urls,
    }


def _steal_these(project: ProjectProfile, winner: PublicSubmission) -> list[str]:
    moves: list[str] = []
    if winner.polish_signals.get("video"):
        moves.append("Ship a tight judge-facing demo video like this winner did.")
    if winner.win_signals:
        moves.append(f"Echo win signal: {winner.win_signals[0]}")
    if winner.selected_tracks:
        moves.append(f"Study how they framed the '{winner.selected_tracks[0]}' track.")
    if winner.sponsor_mentions:
        moves.append(
            f"Make sponsor tech ({', '.join(winner.sponsor_mentions)}) explicit in write-up."
        )
    # Avoid cloning the same idea if very similar
    blob = (project.summary + " " + project.pitch_text).lower()
    if any(t.lower() in blob for t in winner.extracted_topics[:3]):
        moves.append(
            f"You overlap '{winner.title}' thematically — differentiate on depth/metrics, don't clone the surface pitch."
        )
    else:
        moves.append(
            f"Borrow the *structure* of '{winner.title}' (problem → demo → proof), not the domain."
        )
    return moves[:4]


def _synthesize_strategy(
    project: ProjectProfile,
    target: Hackathon,
    patterns: dict[str, Any],
    mapping: dict[str, Any],
    sources: list[dict[str, Any]],
) -> dict[str, Any]:
    title = project.title or "Your project"
    past_edition_titles = [s["title"] for s in sources if s.get("relation") == "past_edition"]
    similar_titles = [s["title"] for s in sources if s.get("relation") == "similar"]

    narrative_bits = []
    if past_edition_titles:
        narrative_bits.append(
            f"Past edition(s) of this series — {', '.join(past_edition_titles)} — show what actually won."
        )
    if similar_titles:
        narrative_bits.append(
            f"Also drawing patterns from similar ended events: {', '.join(similar_titles)}."
        )
    if not narrative_bits:
        narrative_bits.append(
            "No past winners indexed yet for this target — seed or extract winners, then re-run."
        )

    must_ship = list(mapping.get("polish_gaps_vs_winners") or [])
    for req in target.artifact_requirements:
        if req.lower() not in {a.lower() for a in project.artifacts_available}:
            if req not in must_ship:
                must_ship.append(req)

    positioning = (
        f"{title} should enter {target.title} framed as a judge-proof workflow product: "
        f"clear user, live demo in under 90s, and explicit proof against "
        f"{', '.join(target.judging_criteria[:3]) or 'stated criteria'}."
    )
    if patterns.get("common_tracks"):
        positioning += f" Bias submission toward tracks winners used: {', '.join(patterns['common_tracks'][:2])}."

    playbook_steps = [
        "Study 2–3 nearest past winners: note demo length, proof metrics, and track framing.",
        "Rewrite your pitch headline to lead with outcome, not model name.",
        "Match winner polish bar: video + repo + live demo if those rates were high historically.",
        "Pick the track with historical winner density that still fits your stack.",
        "Add one 'proof artifact' winners shared (benchmark, before/after, or eval table).",
        "Differentiate: keep winner *format*, change the niche so you don't look like a remake.",
    ]
    if mapping.get("gap_topics_vs_winners"):
        playbook_steps.insert(
            2,
            "Consider lightly covering winner-common topics you lack: "
            + ", ".join(mapping["gap_topics_vs_winners"][:3])
            + " — only if authentic.",
        )

    nearest = mapping.get("nearest_past_winners") or []
    inspo = []
    for n in nearest[:3]:
        inspo.append(
            {
                "from_winner": n["title"],
                "award": n.get("award"),
                "similarity": n.get("similarity"),
                "moves": n.get("steal_these") or [],
            }
        )

    confidence = 0.35
    if sources:
        confidence = 0.55
    if any(s.get("relation") == "past_edition" for s in sources) and patterns.get("winner_count", 0) >= 2:
        confidence = 0.8
    elif patterns.get("winner_count", 0) >= 2:
        confidence = 0.65

    return {
        "executive_summary": " ".join(narrative_bits),
        "positioning": positioning,
        "must_ship_before_submit": must_ship,
        "heavy_inspo_from": inspo,
        "playbook_steps": playbook_steps,
        "judge_checklist": [
            f"Hit criterion: {c}" for c in (target.judging_criteria or ["Impact", "Demo quality"])[:5]
        ]
        + [f"Signal judges rewarded before: {s}" for s in (patterns.get("recurring_win_signals") or [])[:4]],
        "confidence": confidence,
    }
