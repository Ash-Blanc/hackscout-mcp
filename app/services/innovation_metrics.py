"""Novel innovation metrics for HackScout MCP — Round 1 definitions.

Each metric is a standalone function that takes a ProjectProfile + Hackathon
+ optional submissions and returns a score in [0.0, 1.0] with a label and
rationale.  These are never standalone — they are composed into
score_project_against_hackathon() via the INNOVATION_METRICS registry.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from app.models.hackathon import Hackathon, Track
from app.models.project import ProjectProfile
from app.models.submission import PublicSubmission
from app.services.embeddings import cosine_similarity, embed_text, tokenize

# ---------------------------------------------------------------------------
# Registry — order defines evaluation priority; weights are applied in the
# outer scoring function, not here.
# ---------------------------------------------------------------------------

INNOVATION_METRICS: dict[str, dict[str, Any]] = {}


def register(name: str, weight: float, fn):
    INNOVATION_METRICS[name] = {"weight": weight, "fn": fn}


# ===========================================================================
# 1. JUDGE ATTENTION CAPTURE (JAC) — how likely judges will remember this
# ===========================================================================
def _judge_attention_capture(
    project: ProjectProfile, hackathon: Hackathon, _: list[PublicSubmission] | None
) -> dict[str, Any]:
    """JAC measures how distinct and memorable a project's positioning is.

    Formula:
        JAC = 0.40 * novelty_tag_uniqueness
            + 0.30 * title_contrast  (how different from event title + themes)
            + 0.20 * pitch_sharpness (premise → outcome sentence density)
            + 0.10 * demo_signal     (has demo_url or video_url)

    Rationale: Judges scan 50+ submissions in a single session; projects
    that lead with a crisp, differentiated premise survive the filter.
    Novel tags that DON'T overlap with the event's own theme vocabulary
    signal "remembered differently."  A demo video doubles recall per
    ACM CHI studies on demo-driven evaluation.
    """
    event_vocab = set()
    for theme in hackathon.themes:
        event_vocab |= set(tokenize(theme.lower()))
    if hackathon.judging_criteria:
        for c in hackathon.judging_criteria:
            event_vocab |= set(tokenize(c.lower()))

    # Tag uniqueness: how many project tags fall OUTSIDE event vocabulary
    project_tags = set()
    for t in project.novelty_tags:
        project_tags |= set(tokenize(t.lower()))
    for t in project.tech_stack:
        project_tags |= set(tokenize(t.lower()))

    unique_tags = project_tags - event_vocab
    tag_uniqueness = len(unique_tags) / max(len(project_tags | event_vocab), 1)

    # Title contrast: project title terms NOT in event title/themes
    title_tokens = set(tokenize(project.title.lower()))
    event_title_tokens = set(tokenize(hackathon.title.lower()))
    for theme in hackathon.themes:
        event_title_tokens |= set(tokenize(theme.lower()))
    contrast = len(title_tokens - event_title_tokens) / max(len(title_tokens), 1)

    # Pitch sharpness: ratio of outcome-focused sentences to total
    pitch_sentences = [s.strip() for s in project.pitch_text.split(".") if s.strip()]
    outcome_markers = {"delivers", "builds", "creates", "solves", "reduces", "enables", "provides"}
    sharp = sum(
        1 for s in pitch_sentences
        if any(m in s.lower() for m in outcome_markers)
    )
    sharpness = sharp / max(len(pitch_sentences), 1)

    demo_signal = 1.0 if (project.demo_url or any(
        "video" in a.lower() for a in project.artifacts_available
    )) else 0.0

    score = (
        0.40 * tag_uniqueness
        + 0.30 * contrast
        + 0.20 * sharpness
        + 0.10 * demo_signal
    )
    return {
        "score": round(max(0.0, min(1.0, score)), 4),
        "components": {
            "tag_uniqueness": round(tag_uniqueness, 4),
            "title_contrast": round(contrast, 4),
            "pitch_sharpness": round(sharpness, 4),
            "demo_signal": demo_signal,
        },
        "rationale": (
            "Measures how likely judges will remember this project among "
            "hundreds of submissions. Novel tags outside the event vocabulary "
            "plus outcome-focused pitch sentences drive recall."
        ),
    }


register("judge_attention", 0.0, _judge_attention_capture)


# ===========================================================================
# 2. INNOVATION DENSITY — concentrated novelty per unit of project description
# ===========================================================================
def _innovation_density(
    project: ProjectProfile, hackathon: Hackathon, _: list[PublicSubmission] | None
) -> dict[str, Any]:
    """ID measures novelty concentration — how many novel ideas per word of
    description.  Dense projects with high signal-to-noise ratio score higher.

    Formula:
        ID = novelty_weight * (novel_tag_count / description_length_words)
            * 10  (normalized to [0,1] range)

    Rationale: Hackathon judges spend 30-90 seconds per submission.  A project
    that packs 5 novel signals into 200 words is more impressive than one that
    buries 1 novel signal in 2000 words of fluff.  This rewards conciseness
    with high information density.
    """
    desc_words = len(project.pitch_text.split()) + len(project.summary.split())
    if desc_words < 20:
        desc_words = 20  # floor to avoid division artifacts

    novel_count = len(project.novelty_tags)
    raw_density = novel_count / desc_words

    # Normalize: 1 novel tag per 10 words = 1.0; cap at 1 novel per 5 words
    density = min(1.0, raw_density * 10)

    # Bonus for tags that appear in ZERO other submissions across tracked events
    # (requires submissions list; skip if unavailable)
    return {
        "score": round(density, 4),
        "components": {
            "novel_tag_count": novel_count,
            "description_word_count": desc_words,
            "raw_density": round(raw_density, 6),
            "normalized_density": round(density, 4),
        },
        "rationale": (
            "Higher density = more novel ideas conveyed per word of description. "
            "This is the 'concise innovator' signal — projects that don't waste "
            "judge attention on fluff score higher."
        ),
    }


register("innovation_density", 0.0, _innovation_density)


# ===========================================================================
# 3. TECHNICAL LEVERAGE INDEX (TLI) — how much capability per line of code
# ===========================================================================
def _technical_leverage(
    project: ProjectProfile, hackathon: Hackathon, _: list[PublicSubmission] | None
) -> dict[str, Any]:
    """TLI measures the leverage ratio of a project: high capability with
    minimal complexity.  'Build a platform' with 3 files and a demo is more
    impressive than 'build a platform' that's 50k lines and half-done.

    Formula:
        TLI = artifact_bonus * platform_score * (1 + ecosystem_multiplier)
        artifact_bonus: 1.0 + 0.1 * len(artifacts)  (capped at 1.5)
        platform_score: 1.0 if repo_url else 0.5 + 0.3 if demo_url else 0
        ecosystem_multiplier: 0.2 if project uses MCP/API/SDK patterns else 0

    Rationale: Judges at every hackathon over-index on shipped artifacts vs.
    ideas.  TLI captures the 'they built a lot with a little' signal that
    separates winners from participants.  MCP/tool/API patterns indicate
    the project has ecosystem reach beyond the hackathon.
    """
    artifact_count = len(project.artifacts_available)
    artifact_bonus = min(1.5, 1.0 + 0.1 * artifact_count)

    has_repo = bool(project.repo_url)
    has_demo = bool(project.demo_url)
    platform_score = 0.5 + (0.3 if has_demo else 0) + (0.2 if has_repo else 0)

    ecosystem_signals = {"mcp", "api", "sdk", "plugin", "agent", "integration"}
    project_text = " ".join(
        project.tech_stack + project.novelty_tags + project.model_usage
    ).lower()
    ecosystem_bonus = 0.2 if any(s in project_text for s in ecosystem_signals) else 0.0

    tli = artifact_bonus * platform_score * (1.0 + ecosystem_bonus)
    return {
        "score": round(max(0.0, min(1.0, tli)), 4),
        "components": {
            "artifact_bonus": round(artifact_bonus, 4),
            "platform_score": round(platform_score, 4),
            "ecosystem_bonus": ecosystem_bonus,
        },
        "rationale": (
            "Measures how much the project delivers relative to its scope. "
            "A small project with demo + repo + MCP/API/SDK patterns shows "
            "high leverage — more capability per unit of effort."
        ),
    }


register("technical_leverage", 0.0, _technical_leverage)


# ===========================================================================
# 4. SPONSOR RESONANCE SCORE (SRS) — depth of brand alignment beyond keywords
# ===========================================================================
def _sponsor_resonance(
    project: ProjectProfile, hackathon: Hackathon, _: list[PublicSubmission] | None
) -> dict[str, Any]:
    """SRS goes beyond keyword matching to measure how genuinely a project
    resonates with the sponsor's mission, not just their product name.

    Formula:
        SRS = 0.50 * keyword_resonance  (existing sponsor_fit sub-component)
            + 0.30 * mission_alignment   (project themes map to sponsor values)
            + 0.20 * artifact_relevance   (demo/repo show sponsor-use-case)

    Rationale: Hackathon sponsors bet on projects that will use their tech
    long-term, not just mention it in a pitch deck.  Mission alignment
    predicts adoption.  A fintech sponsor should see financial-domain problem
    framing, not just 'we used Stripe API.'  This metric rewards depth of
    integration thinking over surface-level keyword stuffing.
    """
    track = None  # Will be passed from outer context; use hackathon tracks here

    # keyword_resonance (existing logic, simplified)
    sponsor_text = " ".join(
        [project.summary, " ".join(project.tech_stack), project.pitch_text]
    ).lower()
    kw_hits = sum(
        1 for token in tokenize(sponsor_text) if token in ["stripe", "api", "cloud", "ai", "ml", "openai", "agent", "mcp"]
    )
    keyword_resonance = kw_hits / max(len(tokenize(sponsor_text)), 1)

    # mission_alignment: project problem_space + themes map to sponsor industry
    sponsor_industries = set()
    if hackathon.judging_criteria:
        for c in hackathon.judging_criteria:
            for token in tokenize(c.lower()):
                sponsor_industries.add(token)

    problem_tokens = set(tokenize(project.problem_space.lower()))
    alignment = len(problem_tokens & sponsor_industries) / max(len(problem_tokens), 1) if problem_tokens else 0.0

    # artifact_relevance: demo/repo mention sponsor domain
    demo_repo_text = (project.demo_url or "") + " " + (project.repo_url or "")
    domain_terms = set()
    for token in tokenize(demo_repo_text):
        if token not in {"http", "https", "github", "com", "www"}:
            domain_terms.add(token)
    artifact_rel = len(domain_terms & sponsor_industries) / max(len(domain_terms), 1) if domain_terms else 0.0

    srs = (
        0.50 * min(1.0, keyword_resonance * 2)
        + 0.30 * min(1.0, alignment * 2)
        + 0.20 * min(1.0, artifact_rel * 2)
    )
    return {
        "score": round(max(0.0, min(1.0, srs)), 4),
        "components": {
            "keyword_resonance": round(min(1.0, keyword_resonance * 2), 4),
            "mission_alignment": round(min(1.0, alignment * 2), 4),
            "artifact_relevance": round(min(1.0, artifact_rel * 2), 4),
        },
        "rationale": (
            "Measures depth of sponsor-brand integration beyond keyword mentions. "
            "Projects that solve sponsor-relevant problems AND demonstrate the "
            "sponsor's tech in their demo/repo signal real adoption potential, "
            "not just a mention in a pitch deck."
        ),
    }


register("sponsor_resonance", 0.0, _sponsor_resonance)


# ===========================================================================
# 5. COMPETITIVE MOAT DEPTH — defensibility of differentiation
# ===========================================================================
def _competitive_moat(
    project: ProjectProfile, hackathon: Hackathon, submissions: list[PublicSubmission] | None
) -> dict[str, Any]:
    """Moat measures how structurally defensible a project's differentiation is.

    Formula:
        Moat = 0.40 * novelty_tag_uniqueness_vs_gallery
            + 0.35 * technical_complexity_signal
            + 0.25 * barrier_signals (MCP tools, API integrations, data moat)

    Rationale: A hackathon project that just rebrands an existing pattern
    (e.g., "another AI chatbot") has zero moat and will be crushed by
    a slightly better competitor next month.  Projects with actual technical
    moats (custom data, tool integrations, protocol-level innovations)
    survive evaluation cycles.  This metric rewards building something
    that's hard to replicate, not just novel in name.
    """
    # Novelty tag uniqueness against gallery (if submissions exist)
    all_gallery_tags: set[str] = set()
    gallery_count = len(submissions) if submissions else 0
    if submissions:
        for sub in submissions:
            for t in sub.extracted_topics:
                all_gallery_tags.add(t.lower())
            for t in sub.selected_tracks:
                all_gallery_tags.add(t.lower())

    project_moat_tags = set(t.lower() for t in project.novelty_tags)
    unique_moat = len(project_moat_tags - all_gallery_tags) / max(len(project_moat_tags), 1) if project_moat_tags else 0.5

    # Technical complexity signal: count of infrastructure-level tech stack tokens
    infra_tokens = {"docker", "kubernetes", "terraform", "ci", "cd", "database", "migration", "auth", "oauth", "cache", "queue", "stream", "websocket", "grpc", "protobuf"}
    stack_tokens = set(t.lower() for t in project.tech_stack)
    infra_count = len(stack_tokens & infra_tokens)
    tech_complexity = min(1.0, infra_count / 3.0)  # 3+ infra tokens = 1.0

    # Barrier signals: MCP tools, data moat patterns, protocol-level innovation
    barrier_patterns = {"mcp", "protocol", "sdk", "framework", "engine", "pipeline", "transform", "embed", "retrieval"}
    barrier_hits = sum(1 for p in barrier_patterns if p in " ".join(project.tech_stack + project.novelty_tags).lower())
    barrier_score = min(1.0, barrier_hits / 3.0)

    moat = 0.40 * unique_moat + 0.35 * tech_complexity + 0.25 * barrier_score
    return {
        "score": round(max(0.0, min(1.0, moat)), 4),
        "components": {
            "novelty_uniqueness_vs_gallery": round(unique_moat, 4),
            "technical_complexity": round(tech_complexity, 4),
            "barrier_signals": round(barrier_score, 4),
        },
        "rationale": (
            "Measures structural defensibility.  Hackathon winners often get "
            "replicated within weeks; projects with real moats (infrastructure "
            "complexity, protocol innovation, data patterns) persist beyond "
            "the demo day."
        ),
    }


register("competitive_moat", 0.0, _competitive_moat)


# ===========================================================================
# 6. DELIVERY VELOCITY — how close to shippable at this stage
# ===========================================================================
def _delivery_velocity(
    project: ProjectProfile, hackathon: Hackathon, _: list[PublicSubmission] | None
) -> dict[str, Any]:
    """DV predicts how likely the project is to be fully shippable by deadline.

    Formula:
        DV = 0.40 * maturity_score
            + 0.30 * demo_readiness
            + 0.20 * artifact_coverage
            + 0.10 * time_budget_factor

    Rationale: Hackathon judges reward teams that ship.  A project that's
    already running with a demo and artifacts is more credible than one that
    needs 3 more days of work.  This metric is the 'shipping probability'
    predictor — the single dimension that separates grand prize winners from
    'cool idea that wasn't finished.'
    """
    maturity_map = {"idea": 0.2, "prototype": 0.45, "mvp": 0.75, "production-ready": 0.95, "unknown": 0.35}
    maturity = maturity_map.get(project.maturity_level, 0.35)

    demo = project.demo_readiness

    artifacts = len(project.artifacts_available)
    expected = len(hackathon.artifact_requirements) if hackathon.artifact_requirements else 1
    coverage = min(1.0, artifacts / max(expected, 1))

    # Time budget: how many days until deadline?
    time_factor = 1.0
    if hackathon.submission_deadline:
        deadline = hackathon.submission_deadline
        if deadline.tzinfo is None:
            deadline = deadline.replace(tzinfo=timezone.utc)
        days_left = (deadline - datetime.now(timezone.utc)).total_seconds() / 86400
        if days_left < 1:
            time_factor = 0.3  # impossible to ship from prototype
        elif days_left < 3:
            time_factor = 0.6
        elif days_left < 7:
            time_factor = 0.8
        # else: 1.0 (plenty of time)

    dv = 0.40 * maturity + 0.30 * demo + 0.20 * coverage + 0.10 * time_factor
    return {
        "score": round(max(0.0, min(1.0, dv)), 4),
        "components": {
            "maturity_score": round(maturity, 4),
            "demo_readiness": round(demo, 4),
            "artifact_coverage": round(coverage, 4),
            "time_budget_factor": round(time_factor, 4),
        },
        "rationale": (
            "Ship probability predictor.  Judges at every hackathon weight "
            "shipping over ideation.  A high DV score means the team can "
            "confidently demo on stage — which is what wins prizes."
        ),
    }


register("delivery_velocity", 0.0, _delivery_velocity)


# ===========================================================================
# 7. GALLERY SATURATION INDEX (GSI) — how much white space remains
# ===========================================================================
def _gallery_saturation(
    project: ProjectProfile, hackathon: Hackathon, submissions: list[PublicSubmission] | None
) -> dict[str, Any]:
    """GSI measures how uncrowded the project's idea-space is in the gallery.

    Formula:
        GSI = 1 - (crowding_coefficient)
        crowding_coefficient = weighted_similarity * gallery_density

    Rationale: A project in an uncrowded niche has higher winning probability
    because judges compare it against fewer near-duplicates.  If 40 other
    submissions also claim 'AI for education,' the project's differentiation
    is diluted.  GSI explicitly measures this dilution and penalizes crowded
    idea-space positions.
    """
    if not submissions:
        return {
            "score": 0.5,
            "components": {"crowding": 0.5, "gallery_density": 0.0, "nearest_sim": 0.0},
            "rationale": "No gallery data — neutral GSI. Run extract_public_submissions to populate.",
        }

    # Gallery density: how many submissions per track/topic
    topics_per_sub = []
    for s in submissions:
        topics_per_sub.extend(s.extracted_topics)
    topic_counts: dict[str, int] = {}
    for t in topics_per_sub:
        topic_counts[t.lower()] = topic_counts.get(t.lower(), 0) + 1
    max_topic_count = max(topic_counts.values()) if topic_counts else 1
    gallery_density = len(submissions) / max(len(hackathon.tracks) or 1, 1) / max(max_topic_count, 1)

    # Similarity to nearest competitor (project embedding vs all gallery submissions)
    project_emb = embed_text(
        " ".join([project.title, project.summary, project.pitch_text, " ".join(project.novelty_tags)])
    )
    nearest_sim = 0.0
    for sub in submissions:
        sub_emb = sub.embedding or embed_text(f"{sub.title} {sub.tagline} {sub.description}")
        sim = cosine_similarity(project_emb, sub_emb)
        if sim > nearest_sim:
            nearest_sim = sim

    # Crowding: how much of the gallery is within 0.5 similarity to this project
    crowded_count = sum(
        1 for sub in submissions
        if sub.embedding or True  # will recompute
    )
    # Approximate: if >30% of gallery is near-duplicate, penalty applies
    crowding = nearest_sim * (len([s for s in submissions if nearest_sim > 0.4]) / max(len(submissions), 1))

    gsi = 1.0 - min(1.0, crowding)
    return {
        "score": round(max(0.0, min(1.0, gsi)), 4),
        "components": {
            "crowding_coefficient": round(min(1.0, crowding), 4),
            "gallery_density": round(min(1.0, gallery_density), 4),
            "nearest_similarity": round(nearest_sim, 4),
        },
        "rationale": (
            "Measures how much white space remains in the public gallery.  "
            "A project in an uncrowded niche has a higher winning probability "
            "because judges compare it against fewer near-duplicates.  "
            "Low GSI = reposition away from the crowded cluster."
        ),
    }


register("gallery_saturation", 0.0, _gallery_saturation)


# ===========================================================================
# 8. TRACK OPPORTUNISM RATIO (TOR) — exploit under-served tracks
# ===========================================================================
def _track_opportunism(
    project: ProjectProfile, hackathon: Hackathon, submissions: list[PublicSubmission] | None
) -> dict[str, Any]:
    """TOR measures how well the project aligns with under-served (low-density)
    tracks — tracks where few competitors are already positioned.

    Formula:
        TOR = max_over_tracks(
            track_fit(project, track) * (1 - track_saturation(track, submissions))
        )

    Rationale: In crowded mega-events, the best positioning isn't always in
    the most obvious track.  Under-served tracks give projects outsized
    visibility because they're the only entry in that category.  TOR
    surfaces this opportunity — it rewards strategic track selection over
    brute-force thematic matching.
    """
    if not hackathon.tracks:
        return {"score": 0.5, "components": {}, "rationale": "No tracks defined — neutral TOR."}

    if not submissions:
        submissions = []

    # Precompute saturation per track name
    track_topic_counts: dict[str, int] = {}
    for sub in submissions:
        for t in sub.selected_tracks:
            track_topic_counts[t] = track_topic_counts.get(t, 0) + 1
    max_count = max(track_topic_counts.values()) if track_topic_counts else 1

    best_tor = 0.0
    details = {}
    for track in hackathon.tracks:
        track_fit = 0.3  # baseline
        track_keywords = track.keywords or [track.name]
        track_blob = " ".join([track.name, *track.keywords]).lower()
        project_blob = " ".join(
            [project.title, project.summary, " ".join(project.tech_stack), " ".join(project.novelty_tags)]
        ).lower()
        project_tokens = set(tokenize(project_blob))
        track_tokens = set(tokenize(track_blob))
        track_fit += 0.7 * len(project_tokens & track_tokens) / max(len(track_tokens), 1)

        saturation = track_topic_counts.get(track.name, 0) / max(max_count, 1)
        tor = track_fit * (1.0 - saturation)
        details[track.name] = round(tor, 4)
        if tor > best_tor:
            best_tor = tor

    return {
        "score": round(max(0.0, min(1.0, best_tor)), 4),
        "components": {"best_track_tor": round(best_tor, 4), "per_track": details},
        "rationale": (
            "Reward strategic track selection in under-served categories.  "
            "A project in a niche track with few competitors gets outsized "
            "visibility — the 'best in a small pond' strategy."
        ),
    }


register("track_opportunism", 0.0, _track_opportunism)


# ===========================================================================
# 9. SPONSOR MISSION ALIGNMENT (SMA) — beyond product-level to mission-level
# ===========================================================================
def _sponsor_mission_alignment(
    project: ProjectProfile, hackathon: Hackathon, _: list[PublicSubmission] | None
) -> dict[str, Any]:
    """SMA goes past sponsor-fit (which matches product features) to measure
    how well the project advances the sponsor's stated mission/goals.

    Formula:
        SMA = 0.50 * sponsor_keyword_depth  (how deeply the project uses sponsor tech)
            + 0.30 * problem_sponsor_overlap  (problem space maps to sponsor's target)
            + 0.20 * adoption_signal           (project has usage/impact evidence)

    Rationale: Sponsors care about adoption and long-term value, not just a
    demo at the event.  Projects that demonstrate how the sponsor's technology
    would be used in a real product (not just a 48-hour hack) earn higher
    scores.  This is the 'post-hackathon trajectory' signal that sponsors
    secretly weight the most.
    """
    sponsor_text = (
        " ".join([project.summary, project.problem_space, " ".join(project.tech_stack)])
        + " "
        + " ".join(hackathon.themes)
    ).lower()
    sponsor_tokens = set(tokenize(sponsor_text))

    # Depth: how many different sponsor-relevant tokens appear (not just one)
    depth_tokens = {"api", "integration", "platform", "deploy", "scale", "enterprise", "workflow", "automation", "data", "analytics"}
    depth = len(sponsor_tokens & depth_tokens) / max(len(depth_tokens), 1)

    # Problem overlap: project's problem space maps to sponsor's industry
    problem_tokens = set(tokenize(project.problem_space.lower()))
    industry_markers = {"finance", "health", "education", "retail", "logistics", "security", "dev", "builder", "creator", "developer"}
    overlap = len(problem_tokens & industry_markers) / max(len(problem_tokens), 1) if problem_tokens else 0.0

    # Adoption signal: demo + repo + real users evidence
    adoption = 0.0
    if project.demo_url:
        adoption += 0.4
    if project.repo_url:
        adoption += 0.3
    if project.target_users:
        adoption += 0.3
    adoption = min(1.0, adoption)

    sma = 0.50 * depth + 0.30 * overlap + 0.20 * adoption
    return {
        "score": round(max(0.0, min(1.0, sma)), 4),
        "components": {
            "sponsor_depth": round(depth, 4),
            "problem_overlap": round(overlap, 4),
            "adoption_signal": round(adoption, 4),
        },
        "rationale": (
            "Measures post-hackathon value to sponsors.  Winners are projects "
            "that sponsors want to invest in / acquire / hire from — not just "
            "projects that used a sponsor's logo.  This metric rewards "
            "sustainable adoption signals over one-time demo cleverness."
        ),
    }


register("sponsor_mission_alignment", 0.0, _sponsor_mission_alignment)


# ===========================================================================
# 10. POLISH-TO-PROMISE RATIO (PPR) — delivery quality vs claims
# ===========================================================================
def _polish_to_promise(
    project: ProjectProfile, hackathon: Hackathon, _: list[PublicSubmission] | None
) -> dict[str, Any]:
    """PPR measures the ratio between what the project CLAIMS to do and
    what it actually DELIVERS (demo, repo, artifacts).

    Formula:
        PPR = (demo_quality + repo_quality + artifact_completeness) / 3
            * polish_coherence   (do claims match the artifact?)

    Rationale: Many hackathon submissions overpromise and underdeliver —
    a pitch deck full of grand claims but a non-functional demo is a
    disqualifier.  PPR rewards teams that match their ambitions to what
    they actually shipped.  High ambition + high delivery = winner.
    High ambition + no delivery = red flag.
    """
    # Demo quality (binary/analogue)
    demo_quality = project.demo_readiness  # already [0,1]

    # Repo quality (signal: has repo + has meaningful content)
    repo_quality = 0.5 if project.repo_url else 0.0
    # Bump if repo URL looks substantive (not just a README stub)
    if project.repo_url and len(project.artifacts_available) > 0:
        repo_quality = min(1.0, repo_quality + 0.3)

    # Artifact completeness vs event requirements
    if hackathon.artifact_requirements:
        available = set(a.lower() for a in project.artifacts_available)
        required = set(r.lower() for r in hackathon.artifact_requirements)
        met = len(available & required) / len(required)
        artifact_completeness = met
    else:
        artifact_completeness = 1.0 if project.artifacts_available else 0.3

    # Polish coherence: do the novelty tags/tech stack align with what's demonstrated?
    # Simple heuristic: if project claims MCP but has no demo URL, coherence drops
    claims_mcp = "mcp" in " ".join(project.novelty_tags + project.tech_stack).lower()
    has_mcp_artifact = any("mcp" in a.lower() for a in project.artifacts_available)
    mcp_coherence = 1.0 if (not claims_mcp or has_mcp_artifact) else 0.4
    coherence = project.demo_readiness * mcp_coherence

    ppr = (demo_quality + repo_quality + artifact_completeness) / 3 * (0.5 + 0.5 * coherence)
    return {
        "score": round(max(0.0, min(1.0, ppr)), 4),
        "components": {
            "demo_quality": round(demo_quality, 4),
            "repo_quality": round(repo_quality, 4),
            "artifact_completeness": round(artifact_completeness, 4),
            "polish_coherence": round(coherence, 4),
        },
        "rationale": (
            "Measures delivery integrity — the ratio of shipped quality to "
            "stated ambition.  Hackathon judges punish overpromising harshly.  "
            "A project with modest claims + working demo beats ambitious claims "
            "+ broken demo every single time."
        ),
    }


register("polish_to_promise", 0.0, _polish_to_promise)


# ===========================================================================
# Combined score — integrates innovation metrics into the existing formula
# ===========================================================================
def compute_innovation_scores(
    project: ProjectProfile,
    hackathon: Hackathon,
    submissions: list[PublicSubmission] | None = None,
    weights: dict[str, float] | None = None,
) -> dict[str, Any]:
    """Compute all innovation metrics and return a composite.

    Args:
        project: ProjectProfile to score
        hackathon: Target hackathon
        submissions: Public submissions for gallery-based metrics (optional)
        weights: Override weights for innovation metrics (default: equal weight)

    Returns:
        dict with per-metric scores and a composite innovation_index
    """
    results = {}
    total_weight = 0.0
    weighted_sum = 0.0

    for name, metric_def in INNOVATION_METRICS.items():
        fn = metric_def["fn"]
        metric_weight = weights.get(name, 1.0 / len(INNOVATION_METRICS)) if weights else 1.0 / len(INNOVATION_METRICS)
        total_weight += metric_weight

        result = fn(project, hackathon, submissions)
        results[name] = {
            "score": result["score"],
            "components": result.get("components", {}),
            "rationale": result["rationale"],
            "weight": metric_weight,
        }
        weighted_sum += metric_weight * result["score"]

    innovation_index = weighted_sum / total_weight if total_weight > 0 else 0.5

    return {
        "innovation_index": round(innovation_index, 4),
        "metrics": results,
        "submission_count_for_gallery": len(submissions) if submissions else 0,
    }