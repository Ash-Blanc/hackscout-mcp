from __future__ import annotations

import logging
from pathlib import Path

from dotenv import load_dotenv
from fastmcp import FastMCP

from app import __version__
from app.config import settings
from app.prompts import load_prompt
from app.services.seed_data import ensure_seed_data
from app.storage.repositories import Repository
from app.tools import register_all

load_dotenv()

logging.basicConfig(level=getattr(logging, settings.hackscout_log_level.upper(), logging.INFO))
logger = logging.getLogger("hackscout")

mcp = FastMCP(
    name="HackScout MCP",
    instructions=(
        "HackScout is hackathon intelligence for builders who already have a project. "
        "Prefer specialized scout agents via list_scout_agents / run_scout_agent for "
        "multi-step goals (Nia-style: scoped agents, quick|deep|oracle modes, cited reports). "
        "Use submission_advisor mode=oracle for end-to-end win plans. "
        "Atomic tools remain available for precise single steps. Public data only."
    ),
)

register_all(mcp)


@mcp.resource("hackscout://version")
def resource_version() -> str:
    """Server version and capability flags."""
    import json

    return json.dumps(
        {
            "name": "HackScout MCP",
            "version": __version__,
            "firecrawl_enabled": settings.firecrawl_enabled,
            "tinyfish_enabled": settings.tinyfish_enabled,
            "apodex_enabled": settings.apodex_enabled,
            "agno_enabled": settings.agno_enabled,
            "agno_model": f"{settings.agno_model_provider}:{settings.agno_model_id}",
            "azure_openai_configured": settings.azure_openai_configured,
            "azure_foundry_configured": settings.azure_foundry_configured,
            "openrouter_configured": settings.openrouter_configured,
            "openai_compatible_configured": settings.openai_compatible_configured,
            "docs": "docs/llm-providers.md",
        }
    )


@mcp.resource("hackscout://scoring-framework")
def resource_scoring_framework() -> str:
    """Transparent scoring weights used by fit tools."""
    return load_prompt("fit_explanation.md")


@mcp.resource("hackscout://scout-agents")
def resource_scout_agents() -> str:
    """Nia-inspired specialized agent catalog and usage guide."""
    return load_prompt("scout_agents.md")


@mcp.resource("hackscout://hackathons")
def resource_hackathons() -> str:
    """JSON list of known hackathons in local storage (includes seed data)."""
    import json

    repo = Repository()
    ensure_seed_data(repo)
    items = [
        {
            "id": h.id,
            "title": h.title,
            "status": h.status,
            "url": h.url,
            "themes": h.themes,
            "has_public_gallery": bool(h.public_gallery_url),
        }
        for h in repo.list_hackathons()
    ]
    return json.dumps({"count": len(items), "hackathons": items}, indent=2)


@mcp.resource("hackscout://hackathons/{hackathon_id}")
def resource_hackathon_detail(hackathon_id: str) -> str:
    """Single hackathon record as JSON."""
    import json

    repo = Repository()
    ensure_seed_data(repo)
    h = repo.get_hackathon(hackathon_id)
    if not h:
        return json.dumps({"error": f"Unknown hackathon_id: {hackathon_id}"})
    return h.model_dump_json(indent=2)


@mcp.prompt
def choose_best_track(project_id: str, hackathon_id: str) -> str:
    """Choose the best track for this project."""
    return (
        f"{load_prompt('track_strategy.md')}\n\n"
        f"Use tools: derive_project_profile('{project_id}'), "
        f"list_tracks('{hackathon_id}'), suggest_track_strategy('{project_id}', '{hackathon_id}')."
    )


@mcp.prompt
def summarize_novelty_risks(project_id: str, hackathon_id: str) -> str:
    """Summarize novelty risks for this hackathon."""
    return (
        f"{load_prompt('differentiation.md')}\n\n"
        f"Use tools: extract_public_submissions('{hackathon_id}'), "
        f"score_competitor_crowding('{project_id}', '{hackathon_id}'), "
        f"find_similar_submissions('{project_id}', '{hackathon_id}')."
    )


@mcp.prompt
def generate_uncrowded_submission_angle(project_id: str, hackathon_id: str) -> str:
    """Generate a submission angle that avoids crowded clusters."""
    return (
        f"{load_prompt('differentiation.md')}\n\n"
        f"Use suggest_differentiation_moves('{project_id}', '{hackathon_id}') "
        f"and cluster_competitor_projects('{hackathon_id}'), then rewrite the pitch."
    )


@mcp.prompt
def rewrite_pitch_for_sponsor(
    project_id: str, hackathon_id: str, sponsor_or_track: str
) -> str:
    """Rewrite the pitch for a specific sponsor challenge."""
    return (
        f"{load_prompt('fit_explanation.md')}\n\n"
        f"Project: {project_id}\nHackathon: {hackathon_id}\n"
        f"Target sponsor/track: {sponsor_or_track}\n\n"
        f"Call suggest_track_strategy and score_project_fit, then rewrite the pitch "
        f"explicitly for '{sponsor_or_track}'."
    )


@mcp.prompt
def craft_winner_playbook(project_id: str, hackathon_id: str) -> str:
    """Craft a winning strategy from past edition and similar-event winners."""
    return (
        f"{load_prompt('winner_playbook.md')}\n\n"
        f"Prefer: run_scout_agent('winner_coach', project_id='{project_id}', "
        f"hackathon_id='{hackathon_id}', mode='deep'). "
        f"Or atomic tools: build_winner_playbook / find_past_editions / "
        f"list_winning_submissions."
    )


@mcp.prompt
def run_oracle_submission_plan(project_id: str, hackathon_id: str = "") -> str:
    """Run the Oracle-style multi-phase submission advisor."""
    target = (
        f", hackathon_id='{hackathon_id}'" if hackathon_id else " (auto-pick best target)"
    )
    return (
        "Spawn HackScout's Submission Advisor (Nia Oracle-inspired): "
        "DISCOVER → FIT → WINNERS → GALLERY → SYNTHESIZE.\n\n"
        f"Call run_scout_agent(agent_id='submission_advisor', mode='oracle', "
        f"project_id='{project_id}'{target}, "
        f"goal='Build a concrete plan to maximize win probability'). "
        "Then execute the checklist in the report."
    )


def main() -> None:
    # Ensure DB + seed data exist before serving
    settings.hackscout_db_path.parent.mkdir(parents=True, exist_ok=True)
    ensure_seed_data(Repository())
    logger.info(
        "Starting HackScout MCP v%s (firecrawl=%s tinyfish=%s apodex=%s)",
        __version__,
        settings.firecrawl_enabled,
        settings.tinyfish_enabled,
        settings.apodex_enabled,
    )
    mcp.run()


if __name__ == "__main__":
    main()
