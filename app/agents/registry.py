from __future__ import annotations

from app.agents.types import AgentSpec

AGENT_SPECS: dict[str, AgentSpec] = {
    "opportunity_scout": AgentSpec(
        id="opportunity_scout",
        name="Opportunity Scout",
        description=(
            "Discover and filter ongoing/upcoming hackathons for a goal or project stack. "
            "Like Nia quick research: fast source discovery with ranked candidates."
        ),
        modes=("quick", "deep"),
        required=(),
        optional=("project_id", "query", "mode_filter", "geography", "prize_min"),
        capabilities=("search_hackathons", "get_hackathon_details", "list_tracks"),
    ),
    "fit_strategist": AgentSpec(
        id="fit_strategist",
        name="Fit Strategist",
        description=(
            "Score project→hackathon fit, pick best track, and produce go/no-go rationale. "
            "Scoped like a Nia domain expert over fit-scoring + tracks."
        ),
        modes=("quick", "deep"),
        required=("project_id", "hackathon_id"),
        optional=(),
        capabilities=(
            "score_project_fit",
            "suggest_track_strategy",
            "extract_rules_and_requirements",
        ),
    ),
    "gallery_intel": AgentSpec(
        id="gallery_intel",
        name="Gallery Intel",
        description=(
            "Deploy into a public gallery (Nia Document-Agent style): extract submissions, "
            "cluster ideas, find neighbors, score crowding, suggest differentiation."
        ),
        modes=("quick", "deep"),
        required=("project_id", "hackathon_id"),
        optional=(),
        capabilities=(
            "discover_public_gallery",
            "extract_public_submissions",
            "cluster_competitor_projects",
            "find_similar_submissions",
            "score_competitor_crowding",
            "suggest_differentiation_moves",
        ),
    ),
    "winner_coach": AgentSpec(
        id="winner_coach",
        name="Winner Coach",
        description=(
            "Mine past editions / similar winners and turn them into a Winner Playbook "
            "for the current project + target hackathon."
        ),
        modes=("quick", "deep"),
        required=("project_id", "hackathon_id"),
        optional=(),
        capabilities=(
            "find_past_editions",
            "list_winning_submissions",
            "build_winner_playbook",
        ),
    ),
    "submission_advisor": AgentSpec(
        id="submission_advisor",
        name="Submission Advisor",
        description=(
            "Oracle-style multi-phase advisor: DISCOVER → FIT → WINNERS → GALLERY → SYNTHESIZE. "
            "Best for end-to-end 'how do I win this hackathon' goals."
        ),
        modes=("quick", "deep", "oracle"),
        required=("project_id",),
        optional=("hackathon_id", "top_k"),
        capabilities=(
            "rank_best_targets",
            "suggest_track_strategy",
            "build_winner_playbook",
            "suggest_differentiation_moves",
            "score_competitor_crowding",
        ),
    ),
}


def list_agent_specs() -> list[AgentSpec]:
    return list(AGENT_SPECS.values())


def get_agent_spec(agent_id: str) -> AgentSpec | None:
    return AGENT_SPECS.get(agent_id)
