from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from app.agents.registry import get_agent_spec, list_agent_specs
from app.agents.runners import (
    run_fit_strategist,
    run_gallery_intel,
    run_opportunity_scout,
    run_submission_advisor,
    run_winner_coach,
)
from app.agents.schemas import ScoutReport
from app.agents.types import AgentEvent, Citation, normalize_mode
from app.config import settings
from app.services.apodex_client import ApodexClient
from app.services.seed_data import ensure_seed_data
from app.storage.repositories import Repository

_DETERMINISTIC_RUNNERS = {
    "opportunity_scout": run_opportunity_scout,
    "fit_strategist": run_fit_strategist,
    "gallery_intel": run_gallery_intel,
    "winner_coach": run_winner_coach,
    "submission_advisor": run_submission_advisor,
}


class AgentSession:
    """Mutable run context for deterministic fallback runners."""

    def __init__(
        self,
        *,
        agent_id: str,
        mode: str,
        goal: str,
        project_id: str | None = None,
        hackathon_id: str | None = None,
        extras: dict[str, Any] | None = None,
        repo: Repository | None = None,
    ) -> None:
        self.run_id = f"run-{uuid.uuid4().hex[:12]}"
        self.agent_id = agent_id
        self.mode = mode
        self.goal = goal
        self.project_id = project_id
        self.hackathon_id = hackathon_id
        self.extras = extras or {}
        self.repo = repo or Repository()
        ensure_seed_data(self.repo)
        self.events: list[AgentEvent] = []
        self.citations: list[Citation] = []
        self.started_at = datetime.now(timezone.utc)

    def emit(
        self,
        phase: str,
        tool: str,
        detail: dict[str, Any] | None = None,
        status: str = "ok",
    ) -> None:
        self.events.append(
            AgentEvent(phase=phase, tool=tool, status=status, detail=detail or {})
        )

    def cite(
        self,
        kind: str,
        ref_id: str,
        title: str,
        note: str = "",
    ) -> None:
        if any(c.ref_id == ref_id and c.kind == kind for c in self.citations):
            return
        self.citations.append(Citation(kind=kind, ref_id=ref_id, title=title, note=note))

    @property
    def is_deep(self) -> bool:
        return self.mode in {"deep", "oracle"}

    @property
    def is_oracle(self) -> bool:
        return self.mode == "oracle"


def _ensure_provider_env() -> None:
    """Map settings keys into env vars Agno model providers expect."""
    from app.agents.models import _sync_env_from_settings

    _sync_env_from_settings()


async def run_scout_agent(
    agent_id: str,
    *,
    goal: str = "",
    mode: str = "quick",
    project_id: str | None = None,
    hackathon_id: str | None = None,
    query: str = "",
    top_k: int = 5,
    enrich: bool = False,
    repo: Repository | None = None,
    force_deterministic: bool | None = None,
) -> dict[str, Any]:
    spec = get_agent_spec(agent_id)
    if not spec:
        return {
            "ok": False,
            "error": f"Unknown agent_id: {agent_id}",
            "available": [s.id for s in list_agent_specs()],
        }

    resolved_mode = normalize_mode(mode, spec.modes)
    if mode not in spec.modes and mode != "oracle":
        return {
            "ok": False,
            "error": f"Agent '{agent_id}' does not support mode='{mode}'",
            "supported_modes": list(spec.modes),
        }

    missing = []
    if "project_id" in spec.required and not project_id:
        missing.append("project_id")
    if "hackathon_id" in spec.required and not hackathon_id:
        missing.append("hackathon_id")
    if missing:
        return {"ok": False, "error": f"Missing required inputs: {', '.join(missing)}"}

    use_agno = settings.agno_enabled if force_deterministic is None else not force_deterministic
    if force_deterministic is None and settings.agno_force_deterministic:
        use_agno = False

    if use_agno:
        try:
            return await _run_with_agno(
                agent_id=agent_id,
                spec=spec,
                goal=goal,
                mode=resolved_mode,
                requested_mode=mode,
                project_id=project_id,
                hackathon_id=hackathon_id,
                query=query,
                top_k=top_k,
                enrich=enrich,
                repo=repo,
            )
        except Exception as exc:  # noqa: BLE001
            # Fall back rather than failing the MCP tool entirely
            fallback = await _run_deterministic(
                agent_id=agent_id,
                spec=spec,
                goal=goal,
                mode=resolved_mode,
                project_id=project_id,
                hackathon_id=hackathon_id,
                query=query,
                top_k=top_k,
                enrich=enrich,
                repo=repo,
            )
            fallback["agno_error"] = str(exc)
            fallback["engine"] = "deterministic_fallback"
            return fallback

    return await _run_deterministic(
        agent_id=agent_id,
        spec=spec,
        goal=goal,
        mode=resolved_mode,
        project_id=project_id,
        hackathon_id=hackathon_id,
        query=query,
        top_k=top_k,
        enrich=enrich,
        repo=repo,
    )


async def _run_with_agno(
    *,
    agent_id: str,
    spec: Any,
    goal: str,
    mode: str,
    requested_mode: str,
    project_id: str | None,
    hackathon_id: str | None,
    query: str,
    top_k: int,
    enrich: bool,
    repo: Repository | None,
) -> dict[str, Any]:
    from app.agents.factory import build_agent

    _ensure_provider_env()
    repo = repo or Repository()
    ensure_seed_data(repo)
    started = datetime.now(timezone.utc)
    run_id = f"run-{uuid.uuid4().hex[:12]}"

    agent = build_agent(agent_id)
    prompt = _build_prompt(
        agent_id=agent_id,
        goal=goal or f"Run {spec.name}",
        mode=mode,
        project_id=project_id,
        hackathon_id=hackathon_id,
        query=query,
        top_k=top_k,
    )
    deps = {
        "repo": repo,
        "project_id": project_id,
        "hackathon_id": hackathon_id,
        "mode": mode,
        "top_k": top_k,
        "query": query,
    }

    response = await agent.arun(prompt, dependencies=deps)
    report = _content_to_report(response.content if response else None)
    events = _extract_events(response)
    citations = [
        {"kind": "ref", "ref_id": c, "title": c, "note": "from ScoutReport"}
        for c in (report.get("citations") or [])
    ]

    if enrich:
        apodex = ApodexClient()
        if apodex.enabled:
            report["enrichment"] = await apodex.enrich_opportunity(
                goal or report.get("executive_summary") or "",
                hackathon_id or "general",
                [],
            )

    finished = datetime.now(timezone.utc)
    result = {
        "ok": True,
        "engine": "agno",
        "run_id": run_id,
        "agno_run_id": getattr(response, "run_id", None),
        "agent": {
            "id": spec.id,
            "name": spec.name,
            "mode": mode,
            "requested_mode": requested_mode,
            "capabilities": list(spec.capabilities),
            "framework": "agno",
        },
        "goal": goal or f"Run {spec.name}",
        "project_id": project_id,
        "hackathon_id": hackathon_id,
        "started_at": started.isoformat(),
        "finished_at": finished.isoformat(),
        "duration_ms": int((finished - started).total_seconds() * 1000),
        "events": events,
        "citations": citations,
        "report": report,
        "raw_content": _stringify_content(response.content if response else None),
        "pattern_notes": {
            "source": "Agno Agent/Team + Nia-inspired specialized roles",
            "ideas_used": [
                "Agno Agent with scoped tools + instructions",
                "Agno Team coordinate mode for submission_advisor",
                "Structured ScoutReport output_schema",
                "Domain tools over HackScout storage (grounded)",
            ],
        },
    }
    repo.save_scout_run(result)
    return result


async def _run_deterministic(
    *,
    agent_id: str,
    spec: Any,
    goal: str,
    mode: str,
    project_id: str | None,
    hackathon_id: str | None,
    query: str,
    top_k: int,
    enrich: bool,
    repo: Repository | None,
) -> dict[str, Any]:
    runner = _DETERMINISTIC_RUNNERS.get(agent_id)
    if not runner:
        return {"ok": False, "error": f"No runner registered for {agent_id}"}

    session = AgentSession(
        agent_id=agent_id,
        mode=mode,
        goal=goal or f"Run {spec.name}",
        project_id=project_id,
        hackathon_id=hackathon_id,
        extras={"query": query, "top_k": top_k},
        repo=repo,
    )
    session.emit(
        "INIT",
        "spawn_agent",
        {
            "agent": spec.name,
            "mode": mode,
            "engine": "deterministic",
            "note": "Set OPENAI_API_KEY (or provider key) to use Agno LLM agents",
        },
    )

    try:
        payload = await runner(session)
    except Exception as exc:  # noqa: BLE001
        session.emit("ERROR", "runner", {"error": str(exc)}, status="error")
        result = _finalize_deterministic(session, spec, {"error": str(exc)}, ok=False)
        session.repo.save_scout_run(result)
        return result

    if enrich:
        apodex = ApodexClient()
        if apodex.enabled:
            session.emit("ENRICH", "apodex.enrich_opportunity", {"enabled": True})
            payload["enrichment"] = await apodex.enrich_opportunity(
                goal or (payload.get("executive_summary") or ""),
                hackathon_id or "general",
                list(payload.get("themes") or []),
            )

    result = _finalize_deterministic(session, spec, payload, ok=True)
    session.repo.save_scout_run(result)
    return result


def get_scout_run(run_id: str) -> dict[str, Any]:
    repo = Repository()
    ensure_seed_data(repo)
    stored = repo.get_scout_run(run_id)
    if not stored:
        return {"ok": False, "error": f"Unknown run_id: {run_id}"}
    return {"ok": True, **stored}


def _finalize_deterministic(
    session: AgentSession,
    spec: Any,
    payload: dict[str, Any],
    *,
    ok: bool,
) -> dict[str, Any]:
    finished = datetime.now(timezone.utc)
    return {
        "ok": ok,
        "engine": "deterministic",
        "run_id": session.run_id,
        "agent": {
            "id": spec.id,
            "name": spec.name,
            "mode": session.mode,
            "capabilities": list(spec.capabilities),
            "framework": "deterministic",
        },
        "goal": session.goal,
        "project_id": session.project_id,
        "hackathon_id": session.hackathon_id,
        "started_at": session.started_at.isoformat(),
        "finished_at": finished.isoformat(),
        "duration_ms": int((finished - session.started_at).total_seconds() * 1000),
        "events": [e.to_dict() for e in session.events],
        "citations": [c.to_dict() for c in session.citations],
        "report": payload,
        "pattern_notes": {
            "source": "Deterministic fallback (no LLM key) — same domain tools as Agno",
            "ideas_used": [
                "Specialized agents with scoped capabilities",
                "Mode ladder: quick / deep / oracle",
                "Enable Agno with OPENAI_API_KEY for LLM orchestration",
            ],
        },
    }


def _build_prompt(
    *,
    agent_id: str,
    goal: str,
    mode: str,
    project_id: str | None,
    hackathon_id: str | None,
    query: str,
    top_k: int,
) -> str:
    parts = [
        f"Goal: {goal}",
        f"Mode: {mode}",
        f"Agent: {agent_id}",
    ]
    if project_id:
        parts.append(f"project_id: {project_id}")
    if hackathon_id:
        parts.append(f"hackathon_id: {hackathon_id}")
    if query:
        parts.append(f"search_query: {query}")
    parts.append(f"top_k: {top_k}")
    parts.append(
        "Use your tools. Return a ScoutReport with executive_summary, "
        "key_findings, recommendations, must_ship, risks, citations, confidence, next_actions."
    )
    if agent_id == "submission_advisor":
        parts.append(
            "Coordinate members through DISCOVER → FIT → WINNERS → GALLERY → SYNTHESIZE."
        )
    return "\n".join(parts)


def _content_to_report(content: Any) -> dict[str, Any]:
    if isinstance(content, ScoutReport):
        return content.model_dump()
    if isinstance(content, dict):
        return content
    if content is None:
        return {"executive_summary": "", "key_findings": [], "recommendations": []}
    text = str(content)
    return {
        "executive_summary": text[:2000],
        "key_findings": [],
        "recommendations": [],
        "confidence": 0.5,
    }


def _stringify_content(content: Any) -> str | None:
    if content is None:
        return None
    if isinstance(content, ScoutReport):
        return content.model_dump_json()
    if hasattr(content, "model_dump_json"):
        return content.model_dump_json()
    return str(content)


def _extract_events(response: Any) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = [
        {
            "phase": "INIT",
            "tool": "agno.arun",
            "status": "ok",
            "detail": {"framework": "agno"},
        }
    ]
    if response is None:
        return events

    # Prefer structured messages tool calls when present
    messages = getattr(response, "messages", None) or []
    for msg in messages:
        role = getattr(msg, "role", None) or (msg.get("role") if isinstance(msg, dict) else None)
        tool_calls = getattr(msg, "tool_calls", None)
        if tool_calls:
            for tc in tool_calls:
                name = getattr(tc, "function", None)
                if name is not None:
                    fname = getattr(name, "name", str(name))
                else:
                    fname = getattr(tc, "name", "tool")
                events.append(
                    {
                        "phase": "TOOL",
                        "tool": str(fname),
                        "status": "ok",
                        "detail": {"role": role},
                    }
                )

    raw_events = getattr(response, "events", None) or []
    for ev in raw_events:
        events.append(
            {
                "phase": "EVENT",
                "tool": str(getattr(ev, "event", type(ev).__name__)),
                "status": "ok",
                "detail": {"repr": str(ev)[:300]},
            }
        )

    events.append(
        {
            "phase": "SYNTHESIZE",
            "tool": "output_schema",
            "status": "ok",
            "detail": {"content_type": getattr(response, "content_type", None)},
        }
    )
    return events
