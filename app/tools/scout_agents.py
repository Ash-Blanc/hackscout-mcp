from __future__ import annotations

from typing import Any, Literal

from app.agents.registry import list_agent_specs
from app.agents.runtime import get_scout_run, run_scout_agent


def register(mcp) -> None:
    @mcp.tool(tags={"agents", "nia-inspired"})
    def list_scout_agents() -> dict[str, Any]:
        """List specialized HackScout scout agents (Nia-inspired).

        Prefer these for multi-step goals instead of manually chaining many atomic tools.
        Each agent has scoped capabilities, modes (quick/deep/oracle), and returns
        phased events + citations + a structured report.
        """
        agents = []
        for spec in list_agent_specs():
            agents.append(
                {
                    "id": spec.id,
                    "name": spec.name,
                    "description": spec.description,
                    "modes": list(spec.modes),
                    "required": list(spec.required),
                    "optional": list(spec.optional),
                    "capabilities": list(spec.capabilities),
                }
            )
        from app.agents.models import LATENCY_MODELS
        from app.config import settings

        return {
            "ok": True,
            "count": len(agents),
            "agents": agents,
            "engine": {
                "primary": "agno",
                "agno_enabled": settings.agno_enabled,
                "model_provider": settings.agno_model_provider,
                "model_id": settings.agno_model_id,
                "azure_openai_configured": settings.azure_openai_configured,
                "azure_foundry_configured": settings.azure_foundry_configured,
                "fallback": "deterministic (no Azure/LLM credentials)",
                "latency_model_picks": LATENCY_MODELS,
            },
            "usage": (
                "Call run_scout_agent(agent_id, goal=..., mode='quick'|'deep'|'oracle', "
                "project_id=..., hackathon_id=...). "
                "For end-to-end strategy use agent_id='submission_advisor' mode='oracle'. "
                "Configure AZURE_OPENAI_* for Agno on Azure Foundry (default gpt-4.1-nano)."
            ),
            "pattern": "Agno Agent/Team on Azure Foundry + Nia-inspired roles",
        }

    @mcp.tool(name="run_scout_agent", tags={"agents", "nia-inspired"})
    async def _run_scout_agent(
        agent_id: str,
        goal: str = "",
        mode: Literal["quick", "deep", "oracle"] = "quick",
        project_id: str | None = None,
        hackathon_id: str | None = None,
        query: str = "",
        top_k: int = 5,
        enrich: bool = False,
    ) -> dict[str, Any]:
        """Spawn a specialized scout agent and return its phased, cited report.

        Agents:
        - opportunity_scout — discover/filter hackathons
        - fit_strategist — fit score + track + go/no-go
        - gallery_intel — deploy into a public gallery (Document-Agent style)
        - winner_coach — past-edition / similar winner playbook
        - submission_advisor — Oracle-style multi-phase win plan

        Modes (Nia research ladder):
        - quick — minimal phases
        - deep — richer sources / more neighbors
        - oracle — full DISCOVER→FIT→WINNERS→GALLERY→SYNTHESIZE (submission_advisor)

        Returns run_id, events, citations, and report. Retrieve later via get_scout_run.
        """
        return await run_scout_agent(
            agent_id,
            goal=goal,
            mode=mode,
            project_id=project_id,
            hackathon_id=hackathon_id,
            query=query,
            top_k=top_k,
            enrich=enrich,
        )

    @mcp.tool(name="get_scout_run", tags={"agents", "nia-inspired"})
    def _get_scout_run(run_id: str) -> dict[str, Any]:
        """Fetch a previous scout agent run by run_id (job-style retrieval)."""
        return get_scout_run(run_id)
