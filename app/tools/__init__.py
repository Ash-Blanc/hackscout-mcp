"""MCP tool registration modules."""

from app.tools import (
    competitor_intel,
    discovery,
    fit_scoring,
    monitoring,
    project_analysis,
    scout_agents,
    winner_playbook,
)


def register_all(mcp) -> None:
    discovery.register(mcp)
    project_analysis.register(mcp)
    fit_scoring.register(mcp)
    competitor_intel.register(mcp)
    winner_playbook.register(mcp)
    scout_agents.register(mcp)
    monitoring.register(mcp)
