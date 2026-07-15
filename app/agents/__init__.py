"""Specialized scout agents — Agno Agents/Teams + Nia-inspired roles.

Primary engine: Agno (`Agent` / `Team`) with HackScout domain tools.
Fallback: deterministic runners when no LLM API key is configured.
"""

from app.agents.registry import AGENT_SPECS, get_agent_spec, list_agent_specs
from app.agents.runtime import get_scout_run, run_scout_agent

__all__ = [
    "AGENT_SPECS",
    "get_agent_spec",
    "list_agent_specs",
    "run_scout_agent",
    "get_scout_run",
]
