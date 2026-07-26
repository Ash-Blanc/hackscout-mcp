"""
Scoring Framework Analysis + 10 Novel Metrics for Hackathon Project Scouting
=============================================================================
Author: Hermes Agent (subagent)
Source: /home/ash/lab/hackscout-mcp
"""

ANALYSIS = {
    # ──────────────────────────────────────────────────────────────────────
    # 1. CURRENT FORMULA BREAKDOWN
    # ──────────────────────────────────────────────────────────────────────
    "current_formula": {
        "expression": "0.24*theme + 0.18*stack + 0.18*feasibility + 0.16*sponsor_fit + 0.14*novelty + 0.10*competitive_pressure_adjustment",
        "normalized_weights": (
            WEIGHTS := {
                "theme_match": 0.24,
                "stack_alignment": 0.18,
                "feasibility": 0.18,
                "sponsor_fit": 0.16,
                "novelty": 0.14,
                "competitive_adjustment": 0.10,
            },
            {k: v for k, v in sorted(WEIGHTS.items(), key=lambda x: -x[1])},
        )[1],
        "dimension_breakdown": [
            {
                "dimension": "theme_match",
                "weight": 0.24,
                "method": "Multi-signal keyword overlap: 0.45 * phrase_hit_ratio + 0.35 * keyword_coverage + 0.20 * jaccard_overlap + floor bonuses + dev-tool boost (0.18/0.28)",
                "inputs": ["project.title", "project.summary", "project.problem_space", "project.pitch_text",
                          "project.novelty_tags", "project.tech_stack", "hackathon.themes", "track.keywords", "track.name"],
                "range": "[0.0, 1.0]",
                "floor_bonus": "+0.08 when any signal exists",
                "devtool_bonus": "+0.18 if agent/dev-tool project lands in dev-tool track, +0.10 if event also AI/dev-tool themed",
                "penalty": "overall * 0.75 if theme < 0.25 (weak thematic anchor clause)",
            },
            {
                "dimension": "stack_alignment",
                "weight": 0.18,
                "method": "If AI-marker overlap exists: 0.55 + 0.45 * jaccard; else: 0.3 + 0.7 * jaccard",
                "inputs": ["project.tech_stack", "hackathon.themes", "track.keywords"],
                "range": "[0.35, 1.0] (floor 0.35 when no stack)",
                "ai_bonus": "Projects with AI/LLM/ML stacks get a higher baseline (0.55 vs 0.30) when event is AI-themed",
            },
            {
                "dimension": "feasibility",
                "weight": 0.18,
                "method": "maturity_map[level] + 0.15*demo_readiness + 0.05/artifact - urgency_penalty",
                "inputs": ["project.maturity_level", "project.demo_readiness", "project.artifacts_available",
                          "hackathon.submission_deadline"],
                "range": "[0.0, 1.0]",
                "maturity_map": {"idea": 0.25, "prototype": 0.55, "mvp": 0.80, "production-ready": 0.95, "unknown": 0.45},
                "urgency_penalty": "0.25 if idea/prototype + <2 days; 0.15 if idea + <5 days",
                "note": "Only dimension with a temporal component — penalizes late-stage ideation",
            },
            {
                "dimension": "sponsor_fit",
                "weight": 0.16,
                "method": "If track has sponsor: 0.4 + 0.6 * keyword_coverage(track.requirements, project_blob). Else: 0.35 + theme_match*0.4",
                "inputs": ["project.summary", "project.tech_stack", "project.model_usage", "project.pitch_text",
                          "track.sponsor", "track.requirements", "track.keywords"],
                "range": "[0.2, 1.0]",
                "note": "Only uses keyword_coverage — no embedding or semantic depth. Relies on track having non-empty requirements.",
            },
            {
                "dimension": "novelty",
                "weight": 0.14,
                "method": "1.0 - cosine_similarity(project_embedding, nearest_competitor_embedding)",
                "inputs": ["project.title", "project.summary", "project.problem_space", "project.novelty_tags",
                          "project.pitch_text", "submissions[i].title", "submissions[i].tagline", "submissions[i].description"],
                "range": "[0.0, 1.0] (falls back to 0.50 when no gallery)",
                "embedding_method": "64-dim hashing via blake2b (stable, no external model required)",
            },
            {
                "dimension": "competitive_pressure_adjustment",
                "weight": 0.10,
                "method": "1.0 - max(0, min(1, 0.35*nearest_sim + 0.1*crowded_count)) where crowded = similarity >= 0.50",
                "inputs": ["novelty internal (nearest competitors from gallery)"],
                "range": "[0.0, 1.0] (fallback 0.65 when no gallery)",
                "note": "Inverted pressure — higher crowding = lower adjustment = lower overall. Applied as 1.0 - pressure.",
            },
        ],
        "secondary_adjustments": [
            "Weak theme floor: overall *= 0.75 if theme_match < 0.25",
            "Confidence: 0.75 when submissions exist, 0.60 without (no gallery)",
            "Go/no-go threshold: >= 0.55 go, >= 0.40 maybe, < 0.40 no-go (in track_strategy tool)",
        ],
        "available_inputs_not_in_formula": [
            "project.repo_url, project.demo_url, project.target_users, project.readme_text, project.model_usage",
            "hackathon.judging_criteria, hackathon.rules_text, hackathon.eligibility, hackathon.prize_total_usd",
            "submission.team_name, submission.polish_signals, submission.is_winner, submission.award, submission.placement, submission.win_signals, submission.judge_notes, submission.sponsor_mentions, submission.video_url",
        ],
    },

    # ──────────────────────────────────────────────────────────────────────
    # 2. WEIGHT ANALYSIS
    # ──────────────────────────────────────────────────────────────────────
    "weight_analysis": {
        "total": 1.0,
        "observations": [
            "Theme match dominates at 0.24 — nearly a quarter of the total score. Reflects that fit scoring is primarily about whether the project belongs at the event.",
            "Stack and feasibility are tied at 0.18 each. Stack alignment is the second-strongest 'fit' signal; feasibility is the strongest 'execution' signal.",
            "Sponsor fit at 0.16 is modest given that many hackathons have sponsored tracks with significant prizes. A project could win sponsor track prizes without scoring high on overall fit.",
            "Novelty at 0.14 is the only dimension deriving from the public gallery (competitor data). Without a gallery, this falls to a neutral 0.50 — a large gap.",
            "Competitive pressure at 0.10 is the smallest contributor. It only penalizes when the nearest competitor is >0.50 similar and crowding exceeds 1 project. Effectively, it's a small de-risking signal, not a driver.",
            "The weight structure favors 'fit + execution' (theme+stack+feasibility = 0.60) over 'differentiation' (novelty+competitive = 0.24). Sponsor fit (0.16) sits in between.",
            "No weight is allocated to: team quality, market problem size, demo quality/narrative, ecosystem integration depth, prior-winner pattern matching, or judge-relevant dimensions like presentation readiness.",
            "Confidence score (0.6 without gallery, 0.75 with) is separate from the overall score — it's a trust indicator, not a weight adjustment.",
        ],
        "concentration_risk": "The top-3 dimensions (theme+stack+feasibility = 0.60) all derive from the same limited input: project keywords matching event keywords. This creates a 'keyword echo chamber' — verbose projects with keyword-rich descriptions score higher regardless of actual quality.",
        "discrimination_weakness": "When two projects have similar keyword profiles, the formula cannot distinguish them — novelty (0.14) is the only differentiating dimension, and it relies on the public gallery being non-empty.",
    },

    # ──────────────────────────────────────────────────────────────────────
    # 3. GAP ANALYSIS — What's missing
    # ──────────────────────────────────────────────────────────────────────
    "gaps": {
        "summary": "The current framework excels at answering 'does this project belong at this event?' but is nearly silent on 'will this project actually win?' Six critical dimensions of hackathon competitiveness are missing entirely.",
        "gaps": [
            {
                "gap_id": "GAP-1",
                "name": "Problem Importance & Market Signal",
                "description": "No measurement of whether the problem being solved is genuinely important, urgent, or widely felt. Judges reward projects that address real pain points, not just clever tech.",
                "current_coverage": "None. project.problem_space is read into the theme_match blob but only for keyword overlap, not for assessing problem significance.",
                "available_data": "project.problem_space, project.target_users, project.summary, project.pitch_text",
            },
            {
                "gap_id": "GAP-2",
                "name": "Demo / Presentation Quality",
                "description": "No assessment of how compelling the demo or pitch will be. Judges at hackathons make snap judgments based on demos — polish, narrative arc, visual impact, and interactive elements.",
                "current_coverage": "demo_readiness (0 to 1) exists in feasibility but it's self-reported, not derived from any content analysis. No assessment of demo narrative quality or visual ambition.",
                "available_data": "project.demo_url, project.pitch_text, project.artifacts_available (e.g. 'video'), submission.polish_signals (from past winners), submission.video_url",
            },
            {
                "gap_id": "GAP-3",
                "name": "Sponsor Value Density",
                "description": "No measurement of how many sponsor tracks/challenges a single project could compete in. A project that touches 3 sponsor tracks has 3x the prize surface area.",
                "current_coverage": "sponsor_fit only scores fit against the single best track. It doesn't compute aggregate sponsor alignment or prize surface coverage.",
                "available_data": "hackathon.tracks[i].sponsor, hackathon.tracks[i].prize, hackathon.tracks[i].keywords, project.tech_stack, project.model_usage, project.summary",
            },
            {
                "gap_id": "GAP-4",
                "name": "Ecosystem Integration Depth",
                "description": "No measurement of how deeply the project integrates with real platforms, APIs, or services. Judges reward real integration over standalone demos.",
                "current_coverage": "None. tech_stack is checked for keyword alignment but no assessment of API usage depth, platform-specific hooks, or integration authenticity.",
                "available_data": "project.tech_stack, project.model_usage, project.readme_text, project.repo_url (could infer npm/pypi/crates dependencies)",
            },
            {
                "gap_id": "GAP-5",
                "name": "Prior-Winner Pattern Matching",
                "description": "No comparison against historical winning patterns from similar events. The winner_playbook prompt exists but the scoring formula doesn't use it.",
                "current_coverage": "None at the formula level. The winner_coach agent exists (Agno agent pattern) but its insights don't feed back into the numerical scoring.",
                "available_data": "submission.is_winner, submission.placement, submission.win_signals, submission.polish_signals, submission.judge_notes (for past editions of similar hackathons)",
            },
            {
                "gap_id": "GAP-6",
                "name": "Builder Authenticity & Domain Depth",
                "description": "No assessment of whether the builder genuinely understands the problem domain vs submitting a generic AI wrapper. Specificity of domain language, depth of problem articulation, and originality of approach are invisible.",
                "current_coverage": "None. All text is treated as keyword bags — no entropic or specificity analysis.",
                "available_data": "project.readme_text, project.pitch_text, project.problem_space, project.target_users (specific vs generic descriptions)",
            },
            {
                "gap_id": "GAP-7",
                "name": "Temporal Development Velocity",
                "description": "No assessment of how much progress the team can make between 'now' and the deadline, adjusted for remaining time and current maturity. The current urgency_penalty is purely punitive — it doesn't measure upside.",
                "current_coverage": "The urgency_penalty in feasibility only penalizes low-maturity projects close to deadline. It doesn't estimate completion probability or shipping velocity.",
                "available_data": "project.maturity_level, project.artifacts_available, project.demo_readiness, hackathon.submission_deadline, hackathon.start_at",
            },
            {
                "gap_id": "GAP-8",
                "name": "Differentiation Efficiency",
                "description": "No measurement of how quickly/effectively the project differentiates itself from the crowd. In a 3-minute pitch, first-impression differentiation is critical.",
                "current_coverage": "novelty measures pairwise similarity to competitors but not the efficiency of the differentiation claim in the project's own narrative.",
                "available_data": "project.pitch_text, project.title, project.summary, project.novelty_tags, submission clusters (from cluster_submissions)",
            },
            {
                "gap_id": "GAP-9",
                "name": "Market Impact Surface Area",
                "description": "No measurement of the project's potential real-world impact — users reached, problems solved, efficiency gained. Judges increasingly reward 'shipped' projects over 'demo' projects.",
                "current_coverage": "None. No fields for user count, traction, or market reach are evaluated.",
                "available_data": "project.target_users (specificity), project.repo_url (stars/forks), project.maturity_level (production-ready signals), project.metadata (could contain user data)",
            },
            {
                "gap_id": "GAP-10",
                "name": "Judging Criteria Alignment",
                "description": "Hackathons publish judging criteria but the current formula doesn't read them at all. A project perfectly aligned with event themes may score low on the specific criteria judges actually use.",
                "current_coverage": "hackathon.judging_criteria is a field on the model but is never referenced in ranking.py",
                "available_data": "hackathon.judging_criteria, hackathon.rules_text, hackathon.eligibility, hackathon.tracks[i].requirements",
            },
        ],
    },

    # ──────────────────────────────────────────────────────────────────────
    # 4. PROPOSED METRICS — 10 Novel Dimensions
    # ──────────────────────────────────────────────────────────────────────
    "proposed_metrics": [
        {
            "name": "innovation_signal_strength",
            "formula": "innovation_signal = 0.40 * novelty_tag_entropy(project.novelty_tags) + 0.30 * unique_tech_combination_density(project.tech_stack) + 0.30 * semantic_distinctness(project.pitch_text, all_project_pitch_texts)",
            "rationale": "Current novelty only measures 'different from competitors.' Innovation signal strength measures whether the project is genuinely novel in how it describes itself — high entropy in novelty tags (not generic like 'AI-powered'), unusual tech stack combinations (not just 'Python + React'), and semantically distinct pitch text relative to the corpus of all project descriptions. Judges reward projects that don't just occupy a different vector but demonstrate original thinking in how they frame what they built.",
            "novelty_claim": "Entirely new dimension. Detection of original technical thinking via information-theoretic (entropy) and corpus-relative (semantic distinctness) measures. While the current novelty dimension uses pairwise cosine similarity, this metric uses corpus-level statistics and tag-level entropy — measuring originality of thought, not just difference from nearest neighbor.",
            "weight_suggestion": 0.08,
            "implementation_notes": "novelty_tag_entropy = -sum(p_i * log(p_i)) over tag frequencies across all projects. unique_tech_combination_density = number of tech_stack pairs (2-combos) that appear in <5% of all projects. semantic_distinctness = 1 - max(cos_sim(project_emb, corpus_centroid_emb)). Needs a ProjectProfile corpus to compute corpus-level statistics; bootstrap with rolling window.",
            "data_dependencies": ["project.novelty_tags", "project.tech_stack", "project.pitch_text"],
            "fallback": "0.50 when fewer than 5 projects in corpus — recovers to neutral until enough data accumulates.",
        },
        {
            "name": "judge_attention_capture_index",
            "formula": "JACI = 0.30 * headline_hook_score(project.title, project.summary) + 0.25 * problem_framing_urgency(project.problem_space) + 0.25 * demo_visual_promise(project.artifacts_available, project.demo_url) + 0.20 * pitch_opening_efficiency(project.pitch_text)",
            "rationale": "In a typical hackathon judging session, judges see 30-100 projects and spend under 3 minutes on each. The project that captures attention in the first 15 seconds wins a disproportionate advantage. This metric measures how well the project's title, problem framing, and pitch opening hook the reader — distinct from theme match (which asks 'does this belong') or feasibility (which asks 'can they finish'). It asks 'will anyone care?'",
            "novelty_claim": "No existing hackathon scoring system measures attention capture. This dimension operationalizes 'first-impression competitiveness' — a well-documented judging heuristic in HCI research on competitive evaluation. The headline_hook_score uses linguistic patterns (question-framing, contrast-framing, specificity markers) identified in viral technical writing research.",
            "weight_suggestion": 0.09,
            "implementation_notes": "headline_hook_score: regex-based detection of hook patterns — questions ('How might we'), contrasts ('X without Y'), specificity ('saves 340 developer-hours/month'), numbers, concrete outcomes. problem_framing_urgency: measure density of urgency markers ('critical', 'breaks', 'billions wasted', 'security risk') normalized by project.description length. demo_visual_promise: weighted check for 'video', 'interactive demo', 'live dashboard', 'screenshot', 'walkthrough' in artifacts_available. pitch_opening_efficiency: 'signal density' of first 200 chars of pitch_text — ratio of non-stopword, non-template tokens to total tokens.",
            "data_dependencies": ["project.title", "project.summary", "project.problem_space", "project.artifacts_available", "project.demo_url", "project.pitch_text"],
            "fallback": "0.50 when pitch_text is empty — assumes neutral hook potential.",
        },
        {
            "name": "sponsor_alignment_depth",
            "formula": "sponsor_depth = 0.35 * sponsor_track_coverage(project, hackathon) + 0.30 * prize_surface_area(project, hackathon) + 0.25 * api_platform_affinity(project.model_usage, project.tech_stack, all_sponsor_keywords) + 0.10 * explicit_sponsor_mention_count(project.pitch_text, sponsor_names)",
            "rationale": "Current sponsor_fit scores fit against a single best track. But a project that touches 3 sponsor tracks has 3x the win surface area. Sponsor alignment depth measures aggregate prize potential — how many distinct sponsor challenges a single project can credibly enter, across all tracks. This rewards projects that deliberately build multi-sponsor solutions, which is a sophisticated strategic choice judges notice.",
            "novelty_claim": "Multi-dimensional sponsor surface measurement. Existing systems (including HackScout's own sponsor_fit) optimize for a single track. This metric makes visible a strategic advantage: multi-track projects have strictly higher win probability. Also introduces prize-weighted scoring — not all tracks have equal prizes.",
            "weight_suggestion": 0.07,
            "implementation_notes": "sponsor_track_coverage = number of tracks where keyword_coverage(track.keywords, project_blob) >= 0.3, divided by total sponsor tracks. prize_surface_area = sum(track.prize_value_estimate for each matched track) / hackathon.prize_total_usd. api_platform_affinity: check model_usage and tech_stack against all unique sponsor keywords across all tracks — how many sponsor-specific platforms/APIs does the project use? explicit_sponsor_mention_count: simple substring match of sponsor names in project.pitch_text and project.readme_text.",
            "data_dependencies": ["project.model_usage", "project.tech_stack", "project.summary",
                                "project.pitch_text", "project.readme_text",
                                "hackathon.tracks[].sponsor", "hackathon.tracks[].keywords",
                                "hackathon.tracks[].requirements", "hackathon.tracks[].prize",
                                "hackathon.prize_total_usd"],
            "fallback": "Fall back to current sponsor_fit (single track) when prize data unavailable (0.60 * sponsor_fit).",
        },
        {
            "name": "technical_leverage_ratio",
            "formula": "TLR = 0.50 * abstraction_stack_depth(project.tech_stack, project.model_usage) + 0.30 * integration_count(project.readme_text, project.tech_stack) + 0.20 * output_complexity_per_dependency(project.summary, project.tech_stack)",
            "rationale": "Judges reward leverage — projects that build sophisticated outputs with minimal raw work by composing existing platforms, APIs, and models. A project that builds a functional multi-agent system by composing 5 existing APIs in novel ways is more impressive than one that builds a single-purpose app from scratch. Technical leverage ratio measures output complexity per unit of 'own code' — the force multiplier effect of platform composition.",
            "novelty_claim": "Zero existing hackathon scoring frameworks measure architectural leverage. This metric encodes a specific judging heuristic: 'they did more with less.' It identifies projects that are architecturally sophisticated vs. those that are just dependency-heavy. The abstraction_stack_depth term specifically rewards projects that compose at multiple layers (infra + platform + AI model + application logic).",
            "weight_suggestion": 0.06,
            "implementation_notes": "abstraction_stack_depth: classify each tech_stack item into layers (infrastructure, platform, framework, model, application). Score = number of distinct layers with >=1 item, normalized to [0,1]. integration_count: count unique platform/API references in readme_text (regex for 'api', 'sdk', 'integrat', 'webhook', 'connect') and cross-reference with tech_stack. output_complexity_per_dependency: embedding distance between project.summary centroid and the centroid of its combined dependency keywords — complex projects that use few dependencies have a high ratio.",
            "data_dependencies": ["project.tech_stack", "project.model_usage", "project.readme_text", "project.summary"],
            "fallback": "0.50 when readme_text is empty — uses only tech_stack layers.",
        },
        {
            "name": "market_signal_extraction",
            "formula": "MSE = 0.35 * target_user_specificity(project.target_users) + 0.30 * problem_validation_signal(project.problem_space, project.readme_text) + 0.25 * competitor_awareness(project.pitch_text, project.summary) + 0.10 * traction_proxy(project.repo_url, project.maturity_level, project.demo_url)",
            "rationale": "The most dangerous gap in the current framework: a project that solves a real, validated market problem has exponentially higher win potential than one that builds in a vacuum. Judges (especially VC-backed ones at tech events) increasingly ask 'who is this for' and 'how do you know this is a real problem.' Market signal extraction measures the depth of market awareness in the project's description — not just the problem space, but evidence that real users exist.",
            "novelty_claim": "No hackathon scout measures market validation signals from unstructured text. This introduces a market-research lens that aligns hackathon project evaluation with investor-grade diligence. The competitor_awareness term is especially novel — it measures whether the project explicitly acknowledges alternatives and explains differentiation, which is a strong signal of domain maturity.",
            "weight_suggestion": 0.08,
            "implementation_notes": "target_user_specificity: ratio of specific user descriptors (job titles, demographics, count ranges like '1000+') to generic ones ('users', 'people', 'everyone') in target_users list. problem_validation_signal: regex for validation language in project.problem_space + readme_text — 'survey', 'interviewed', 'user research', 'validated', '50% of', 'revenue', 'churn', 'NPS', and numerical claims. competitor_awareness: binary + density check for competitor mentions — 'unlike X', 'alternatives', 'existing solutions', 'current approach', 'instead of'. traction_proxy: 1.0 if repo_url has npm/pypi package + maturity >= mvp; 0.7 if maturity >= prototype + demo_url; else 0.3.",
            "data_dependencies": ["project.target_users", "project.problem_space", "project.readme_text",
                                "project.pitch_text", "project.summary", "project.repo_url",
                                "project.maturity_level", "project.demo_url"],
            "fallback": "0.40 when readme_text and target_users are both empty.",
        },
        {
            "name": "demo_impact_potential",
            "formula": "DIP = 0.30 * demo_narrative_arc_score(project.pitch_text) + 0.25 * visual_interactivity(project.artifacts_available, project.demo_url) + 0.20 * live_system_signal(project.readme_text, project.maturity_level) + 0.15 * artifact_completeness(project.artifacts_available) + 0.10 * video_production_value(project.artifacts_available, submission.polish_signals)",
            "rationale": "Current feasibility measures whether the project CAN be demoed (demo_readiness). Demo impact potential measures whether the demo WILL be memorable. Hackathons are won on demo day — the project with the most compelling live demonstration has an outsized win probability regardless of backend quality. This metric assesses narrative arc (does the pitch tell a story with tension and resolution), visual polish, and live-system authenticity.",
            "novelty_claim": "Distinct from demo_readiness (which is self-reported probability). DIP uses content analysis of the pitch structure, artifact checklist analysis, and production-readiness signals to predict demo quality. The narrative_arc_score applies a simplified version of Freytag's pyramid analysis to the pitch text — detecting setup, conflict, resolution patterns.",
            "weight_suggestion": 0.10,
            "implementation_notes": "demo_narrative_arc_score: detect narrative structure in pitch_text — 'the problem is' (setup), 'but' (conflict), 'so we built' (resolution), 'see how' (demo call), 'in production' (outcome). Each phase present = +0.25. visual_interactivity: 1.0 if 'interactive demo', 'dashboard', 'live app', 'web app' in artifacts; 0.6 if 'screenshot'/'demo video'; 0.3 if only 'readme'/'slides'. live_system_signal: detect production deployment language in readme_text — 'deployed at', 'live at', 'https://', 'download', 'install', plus production-ready maturity. artifact_completeness: ratio of hackathon.artifact_requirements met by project.artifacts_available. video_production_value: if polish_signals contains 'polished_demo' or 'video_production' or project has video artifact.",
            "data_dependencies": ["project.pitch_text", "project.artifacts_available", "project.demo_url",
                                "project.readme_text", "project.maturity_level",
                                "hackathon.artifact_requirements",
                                "submission.polish_signals (if past winner data)",
                                "project.demo_readiness"],
            "fallback": "0.60 * project.demo_readiness when pitch_text is empty.",
        },
        {
            "name": "differentiation_velocity",
            "formula": "DV = 0.40 * hook_placement_lead(project.title, project.summary, nearest_competitors) + 0.30 * first_paragraph_distinctiveness(project.pitch_text, nearest_competitors) + 0.20 * novelty_tag_uniqueness(project.novelty_tags, all_novelty_tags) + 0.10 * track_avoidance_signal(project, submission_clusters)",
            "rationale": "In a sea of similar projects, the one that communicates its unique value first wins. Differentiation velocity measures how quickly — in words, not minutes — a project establishes what makes it different. This is a refinement of the novelty concept: instead of asking 'is the idea different?' it asks 'can the judge TELL it's different within 5 seconds of reading?'",
            "novelty_claim": "Temporal information-theoretic metric unique to competitive evaluation. Measures the prefix-efficiency of differentiation — how few tokens are needed to establish uniqueness. Combines concept from information retrieval (first-result distinctiveness) with cognitive science (primacy effect in evaluation). The track_avoidance_signal term is especially novel: it rewards projects whose keywords deliberately avoid the most crowded clusters, suggesting strategic differentiation.",
            "weight_suggestion": 0.07,
            "implementation_notes": "hook_placement_lead: for each of the top-3 nearest competitors, compute cosine_similarity between project.title and competitor.title, then between project.summary[:100] and competitor.summary[:100]. Average inverse similarity gives 'how quickly do I realize this is different.' first_paragraph_distinctiveness: embed first 300 chars of pitch_text vs first 300 chars of each competitor pitch. Distinctiveness = 1 - avg similarity. novelty_tag_uniqueness: for each novelty_tag, compute frequency across all projects. Weight = -log(frequency/total). Sum, normalize. track_avoidance_signal: from cluster_submissions, identify the most crowded clusters by track. If project's best track is NOT the most crowded one, +1.0. Else, score = 1 - (crowded_rank / total_tracks).",
            "data_dependencies": ["project.title", "project.summary", "project.pitch_text",
                                "project.novelty_tags",
                                "nearest_competitors (from _novelty_and_pressure)",
                                "submission_clusters (from cluster_submissions)",
                                "all novelty tags across projects"],
            "fallback": "0.50 when no competitors exist (no gallery) — can't differentiate from nothing.",
            "correction": "When competitors list is empty, this metric should have no effect (weight zeroed out or set to neutral 0.50 with low confidence).",
        },
        {
            "name": "ecosystem_integration_density",
            "formula": "EID = 0.30 * platform_surface_area(project.tech_stack, project.model_usage) + 0.25 * api_touchpoint_count(project.readme_text) + 0.20 * cross_ecosystem_bridges(project.tech_stack) + 0.15 * deployment_realness(project.repo_url, project.demo_url) + 0.10 * data_source_diversity(project.readme_text, project.summary)",
            "rationale": "Modern hackathons reward projects that demonstrate real-world integration — not just a single-platform app but a system that connects multiple services, pulls real data, and shows production-minded architecture. Ecosystem integration density measures how many distinct platforms, APIs, data sources, and deployment targets a project touches. Judges see a single API call as a proof of concept; 5+ integrated services as a production-ready system.",
            "novelty_claim": "No existing scout models measure integration breadth as a quality signal. Borrows from software architecture metrics (coupling, fan-out) and applies them to hackathon competitiveness. The cross_ecosystem_bridges term specifically rewards projects that connect DIFFERENT ecosystems (e.g. Slack + Stripe + OpenAI vs three AWS services) — showing architectural sophistication and composability thinking.",
            "weight_suggestion": 0.06,
            "implementation_notes": "platform_surface_area: count distinct platforms/ecosystems represented in tech_stack + model_usage, normalized by max observed (sigmoid). Examples: AWS=cloud, OpenAI=ai-model, Stripe=payments, Slack=communication. api_touchpoint_count: count API references in readme_text ('api', 'graphql', 'rest', 'sdk', 'endpoint', 'webhook') — ranges from 0 typically to 10+ for deeply integrated projects. cross_ecosystem_bridges: count unique pairs of platforms from DIFFERENT categories. deployment_realness: 0 if no URL, 0.4 if demo_url only, 0.7 if repo_url with git-based evidence (non-empty, recent), 1.0 if both + maturity >= mvp. data_source_diversity: count distinct data-source indicators in readme/summary — 'database', 'api', 'scrape', 'stream', 'real-time', 'webhook', 'file', 'user input'.",
            "data_dependencies": ["project.tech_stack", "project.model_usage", "project.readme_text",
                                "project.repo_url", "project.demo_url", "project.summary",
                                "project.maturity_level"],
            "fallback": "0.40 when readme_text is empty — uses only tech_stack + model_usage platform count.",
        },
        {
            "name": "prior_winner_pattern_resonance",
            "formula": "PWPR = 0.35 * win_pattern_similarity(project, historical_winners_by_track) + 0.25 * polish_signal_proximity(project, historical_winners) + 0.20 * prize_tier_alignment(project, hackathon.tracks) + 0.20 * track_meta_match(project, historically_winning_track_patterns)",
            "rationale": "Hackathons have patterns — certain track types, tech stacks, demo styles, and problem spaces consistently win. The winner_playbook prompt exists but is purely advisory. PWPR makes it quantitative: how well does this project match the profile of past winners at this event series or similar events? A project that matches winner patterns has a statistically higher win probability, independent of how novel or feasible it is.",
            "novelty_claim": "Entirely new dimension based on reverse-engineering winning patterns from historical data. Introduces supervised learning concepts into hackathon scouting: historical winner profiles act as learned centroids. The polish_signal_proximity term uses the submission.polish_signals field (which tracks whether winners had 'polished_demo', 'production_url', 'video_walkthrough', etc.) to compare the current project's readiness against known winner profiles.",
            "weight_suggestion": 0.07,
            "implementation_notes": "win_pattern_similarity: build a feature vector from project (tech_stack normalized, maturity_level, demo_readiness, novelty_tags). Compute centroid of historical winners' feature vectors. Score = 1 - normalized distance from project to centroid. polish_signal_proximity: project has {artifacts_available, demo_readiness, maturity_level}. Compare to the typical polish signal profile of winners: what fraction of winner polish_signals does the project also have? prize_tier_alignment: does the project target tracks with historically larger prizes? Score = sum(prize_weight(track)) / max_prize. track_meta_match: from historical data, which track names/keywords correlate with winning? Compute a jaccard score between project keywords and historically-winning track keywords.",
            "data_dependencies": ["submission.is_winner", "submission.win_signals", "submission.polish_signals",
                                "submission.placement", "submission.award", "submission.selected_tracks",
                                "submission.judge_notes",
                                "hackathon.tracks[].prize", "hackathon.tracks[].name",
                                "project.all fields",
                                "hackathon.title (for same-series matching)"],
            "fallback": "0.50 when fewer than 3 historical winners exist in the database — no statistical basis.",
            "cold_start": "Requires minimum of 3 historical winners in the same event series or similar events (matched by hackathon.title pattern or themes overlap >= 0.5) before this activates.",
        },
        {
            "name": "builder_authenticity_signal",
            "formula": "BAS = 0.30 * domain_depth(project.problem_space, project.summary) + 0.25 * specificity_density(project.pitch_text, project.readme_text) + 0.20 * architecture_originality(project.tech_stack, project.novelty_tags, project.readme_text) + 0.15 * readme_effort(project.readme_text) + 0.10 * non_template_signal(project.pitch_text, project.readme_text)",
            "rationale": "The flood of AI-generated and template-driven hackathon projects makes authenticity a competitive advantage. Judges — especially experienced ones — can spot generic 'AI-powered X for Y' projects instantly. Builder authenticity measures whether the project shows signs of genuine domain expertise, original architectural decisions, and thoughtful communication. A project whose description reads like someone who actually uses the product vs. someone who generated a pitch.",
            "novelty_claim": "First measurement of signal authenticity in hackathon project descriptions. Operates on an adversarial assumption: many projects are generic, and the ones that avoid generic patterns have higher win probability. Uses information-theoretic measures (specificity density = ratio of rare to common word bigrams) and architecture originality (do they explain WHY they chose a stack, not just WHAT they chose). The readme_effort term is deliberately skeptical — long readmes with original diagrams, code snippets, and architecture decisions signal genuine effort.",
            "weight_suggestion": 0.06,
            "implementation_notes": "domain_depth: measure usage of domain-specific terminology in problem_space vs summary. Use TF-IDF against a general-English corpus; high IDF terms indicate specific domain knowledge. specificity_density: ratio of tokens that are domain-specific (nouns, proper nouns, numbers, metrics) to total tokens. High = specific communication. Low = generic filler. architecture_originality: parse tech_stack for unusual combinations (using a baseline distribution). If the project uses 'PostgreSQL + Redis' (common), low score. If it uses 'SurrealDB + Qdrant + WebAssembly' (rare combo), high score. Cross-reference with readme for justification. readme_effort: length + structure score — does readme have sections (Architecture, Setup, API, Screenshots, Tests), total character count (capped at 10k for scoring), and code block presence? non_template_signal: detect template phrases ('AI-powered', 'revolutionary', 'cutting-edge', 'seamless', 'leveraging') — each hit deducts from score. Also check for first-person vs third-person language (specific builders are more likely to say 'we built').",
            "data_dependencies": ["project.problem_space", "project.summary", "project.pitch_text",
                                "project.readme_text", "project.tech_stack", "project.novelty_tags"],
            "fallback": "0.45 when readme_text is empty — penalized for lack of depth evidence but not eliminated.",
            "template_penalty_list": ["AI-powered", "revolutionary", "cutting-edge", "seamless", "leveraging",
                                      "game-changer", "next-gen", "state-of-the-art", "robust", "scalable",
                                      "intuitive", "innovative"],
        },
    ],
}


if __name__ == "__main__":
    import json
    import sys

    # Print summary
    print("=" * 72)
    print(" HACKSCOUT-MCP — SCORING ANALYSIS & 10 NOVEL METRICS")
    print("=" * 72)
    print()
    print(f"Current formula: {ANALYSIS['current_formula']['expression']}")
    print()

    print("--- WEIGHT ANALYSIS ---")
    for obs in ANALYSIS["weight_analysis"]["observations"]:
        print(f"  • {obs}")
    print()

    print("--- GAP ANALYSIS ({0} gaps) ---".format(len(ANALYSIS["gaps"]["gaps"])))
    for gap in ANALYSIS["gaps"]["gaps"]:
        print(f"  {gap['gap_id']}: {gap['name']}")
    print()

    print("--- 10 NOVEL METRICS ---")
    for i, m in enumerate(ANALYSIS["proposed_metrics"], 1):
        print(f"  {i:2d}. {m['name']} (weight: {m['weight_suggestion']})")
        print(f"      Formula: {m['formula'][:80]}...")
        print(f"      Claim: {m['novelty_claim'][:100]}...")

    # Write JSON version alongside
    out_path = "/home/ash/lab/hackscout-mcp/docs/scoring_analysis_and_proposed_metrics.json"
    with open(out_path, "w") as f:
        json.dump(ANALYSIS, f, indent=2, default=str)
    print(f"\nJSON written to: {out_path}")
    print("Python dict available as: scoring_analysis_and_proposed_metrics.ANALYSIS")
