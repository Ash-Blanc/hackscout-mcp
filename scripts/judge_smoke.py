#!/usr/bin/env python3
"""Fast, offline eligibility check for the HackScout Developer Tools demo."""

from __future__ import annotations

from app.models.hackathon import Hackathon, Track
from app.models.project import ProjectProfile
from app.services.ranking import score_project_against_hackathon
from app.tools import register_all


class CaptureMCP:
    """Minimal registrar used to verify the in-process MCP tool surface."""

    def __init__(self) -> None:
        self.tools: dict[str, object] = {}

    def tool(self, fn=None, **kwargs):
        name = kwargs.get("name")

        def decorate(function):
            self.tools[name or function.__name__] = function
            return function

        return decorate(fn) if fn else decorate


def main() -> int:
    mcp = CaptureMCP()
    register_all(mcp)
    required_tools = {"analyze_project", "rank_best_targets", "suggest_track_strategy", "run_scout_agent"}
    missing = required_tools - set(mcp.tools)
    assert not missing, f"Missing MCP tools: {sorted(missing)}"

    project = ProjectProfile(
        id="judge-hackscout",
        title="HackScout MCP",
        summary="FastMCP developer tool for agentic hackathon discovery, fit scoring, and public gallery intelligence.",
        problem_space="developer tooling for builders and agent runtimes",
        tech_stack=["python", "fastmcp", "mcp", "openai", "agents"],
        novelty_tags=["mcp", "agent tooling", "api", "developer tools"],
        maturity_level="mvp",
        demo_readiness=0.8,
        artifacts_available=["github repo", "demo", "write-up"],
        pitch_text="An MCP API that helps developer agents choose a hackathon track and improve a submission.",
    )
    build_week = Hackathon(
        id="build-week-fixture",
        title="OpenAI Build Week fixture",
        url="https://example.test/build-week",
        status="ongoing",
        themes=["AI", "building with Codex", "developer workflows"],
        tracks=[
            Track(id="apps", hackathon_id="build-week-fixture", name="Apps for Your Life"),
            Track(id="work", hackathon_id="build-week-fixture", name="Work & Productivity"),
            Track(id="devtools", hackathon_id="build-week-fixture", name="Developer Tools"),
        ],
    )
    score = score_project_against_hackathon(project, build_week)
    assert score.track_id == "devtools", f"Expected Developer Tools, got {score.track_id}"

    print(f"PASS: registered {len(mcp.tools)} tools")
    print(f"PASS: fixture recommendation = {score.metadata['best_track']['name']} ({score.overall_score:.0%})")
    print("Offline judge smoke passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
