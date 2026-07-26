"""Build Agno Agents / Team for HackScout scout roles."""

from __future__ import annotations

from agno.agent import Agent
from agno.team import Team
from agno.team.mode import TeamMode

from app.agents.models import build_model
from app.agents.schemas import ScoutReport
from app.agents.toolkit import (
    ADVISOR_LEADER_TOOLS,
    FIT_TOOLS,
    GALLERY_TOOLS,
    OPPORTUNITY_TOOLS,
    WINNER_TOOLS,
)


def _base_kwargs(name: str, role: str, tools: list, instructions: list[str]) -> dict:
    """Build Agent kwargs.

    Note: several OpenAI-compatible providers (Fireworks GLM, etc.) reject
    ``response_format`` (structured output) when tools/function-calling are also
    set. Scout agents always need tools for grounded data, so we skip
    ``output_schema`` whenever tools are present and instruct JSON via prompt.
    Runtime still parses free-form / JSON content into ScoutReport.
    """
    json_instruction = (
        "When finished, respond with a single JSON object matching ScoutReport: "
        '{"executive_summary": str, "key_findings": [str], "recommendations": [str], '
        '"confidence": float 0-1}. Do not invent hackathons, scores, or submissions — '
        "only use tool results."
    )
    instr = list(instructions) + ([json_instruction] if tools else [])
    kwargs: dict = {
        "id": name.lower().replace(" ", "-"),
        "name": name,
        "role": role,
        "model": build_model(),
        "tools": tools,
        "instructions": instr,
        "markdown": False,
        "add_dependencies_to_context": True,
    }
    # Only use structured output when no tools (providers that support both are rare).
    if not tools:
        kwargs["output_schema"] = ScoutReport
    return kwargs


def build_opportunity_scout() -> Agent:
    return Agent(
        **_base_kwargs(
            "Opportunity Scout",
            "Discovers and filters ongoing/upcoming hackathons for the builder's stack/goal.",
            OPPORTUNITY_TOOLS,
            [
                "You are HackScout Opportunity Scout.",
                "Use tools to search real stored hackathons — never invent events.",
                "Prefer ongoing/upcoming events that match the project stack and goal.",
                "Cite hackathon ids/titles in citations.",
                "Return a ScoutReport with ranked recommendations.",
            ],
        )
    )


def build_fit_strategist() -> Agent:
    return Agent(
        **_base_kwargs(
            "Fit Strategist",
            "Scores project-to-hackathon fit and recommends the best track.",
            FIT_TOOLS,
            [
                "You are HackScout Fit Strategist.",
                "Load the project and hackathon, then call tool_score_fit.",
                "Explain go/no-go using dimension scores, missing requirements, and risks.",
                "Recommend one track with rationale.",
                "Never invent scores — use tool output.",
            ],
        )
    )


def build_gallery_intel() -> Agent:
    return Agent(
        **_base_kwargs(
            "Gallery Intel",
            "Deploys into one public gallery to analyze crowding and differentiation.",
            GALLERY_TOOLS,
            [
                "You are HackScout Gallery Intel (Document-Agent style for one gallery).",
                "Call tool_gallery_intel for the given project and hackathon.",
                "Only use publicly visible submission data.",
                "Summarize crowding, nearest competitors, and concrete differentiation moves.",
            ],
        )
    )


def build_winner_coach() -> Agent:
    return Agent(
        **_base_kwargs(
            "Winner Coach",
            "Mines past editions and similar winners into a winning strategy.",
            WINNER_TOOLS,
            [
                "You are HackScout Winner Coach.",
                "Find past editions, list winners, then build a winner playbook.",
                "Heavy inspo from real winners — adapt patterns, do not copy code/brands.",
                "Emphasize must-ship polish items and judge checklist.",
            ],
        )
    )


def build_submission_advisor_team() -> Team:
    """Oracle-style team: leader coordinates specialized members (Agno Team)."""
    opportunity = build_opportunity_scout()
    fit = build_fit_strategist()
    winners = build_winner_coach()
    gallery = build_gallery_intel()
    model = build_model()

    return Team(
        id="submission-advisor",
        name="Submission Advisor",
        model=model,
        mode=TeamMode.coordinate,
        members=[opportunity, fit, winners, gallery],
        tools=ADVISOR_LEADER_TOOLS,
        instructions=[
            "You are HackScout Submission Advisor (Oracle-style coordinator).",
            "Phases: DISCOVER → FIT → WINNERS → GALLERY → SYNTHESIZE.",
            "If no hackathon_id is given, ask Opportunity Scout / use tool_rank_targets to pick one.",
            "Then Fit Strategist for go/no-go, Winner Coach for past-winner playbook,",
            "Gallery Intel for live crowding (if gallery exists).",
            "Synthesize one concrete submission plan with checklist.",
            "Use only tool/member outputs — never invent hackathons or winners.",
            "Public data only.",
            # Avoid output_schema+tools (Fireworks/GLM and similar reject both).
            "When finished, respond with JSON ScoutReport: "
            '{"executive_summary": str, "key_findings": [str], '
            '"recommendations": [str], "confidence": float 0-1}.',
        ],
        markdown=False,
        show_members_responses=True,
        add_dependencies_to_context=True,
    )


def build_agent(agent_id: str) -> Agent | Team:
    builders = {
        "opportunity_scout": build_opportunity_scout,
        "fit_strategist": build_fit_strategist,
        "gallery_intel": build_gallery_intel,
        "winner_coach": build_winner_coach,
        "submission_advisor": build_submission_advisor_team,
    }
    builder = builders.get(agent_id)
    if not builder:
        raise KeyError(agent_id)
    return builder()
