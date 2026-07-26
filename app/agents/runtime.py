from __future__ import annotations

import asyncio
import json
import re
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

# Keep quick-mode interactions responsive when a configured model gateway is
# unavailable.  A deterministic report is more useful than an indefinitely
# pending provider request.
_AGNO_QUICK_TIMEOUT_SECONDS = 20
_AGNO_RETRIES = 1


class ScoutReportParseError(ValueError):
    """Raised when a provider response cannot produce a useful ScoutReport."""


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

    response = await _arun_with_retry(agent, prompt, deps, mode)
    report = _content_to_report(response.content if response else None)
    if _is_provider_failure_report(report):
        raise ScoutReportParseError("Provider returned an error message instead of a ScoutReport")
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


async def _arun_with_retry(
    agent: Any, prompt: str, dependencies: dict[str, Any], mode: str
) -> Any:
    """Run an Agno agent once more for transient provider failures only."""
    attempts = _AGNO_RETRIES + 1
    last_error: Exception | None = None
    for attempt in range(attempts):
        try:
            if mode == "quick":
                return await asyncio.wait_for(
                    agent.arun(prompt, dependencies=dependencies),
                    timeout=_AGNO_QUICK_TIMEOUT_SECONDS,
                )
            return await agent.arun(prompt, dependencies=dependencies)
        except asyncio.TimeoutError as exc:
            last_error = TimeoutError(
                f"Agno {mode} run timed out after {_AGNO_QUICK_TIMEOUT_SECONDS}s"
            )
        except Exception as exc:  # noqa: BLE001
            # output_schema / response_format incompatibilities are deterministic:
            # retrying the same request cannot repair them.
            if _is_schema_error(exc):
                raise
            last_error = exc
        if attempt + 1 < attempts:
            await asyncio.sleep(0)
    assert last_error is not None
    raise last_error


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
    for candidate in _report_candidates(content):
        data = _decode_report_json(candidate)
        if _looks_like_report(data):
            return _clean_report(data)

    text = _stringify_content(content) or ""
    return {
        "executive_summary": text[:2000],
        "key_findings": [],
        "recommendations": [],
        "confidence": 0.5,
    }


def _report_candidates(content: Any) -> list[str | dict[str, Any]]:
    """Extract report-shaped JSON from content, fences, and tool arguments."""
    if isinstance(content, dict):
        candidates: list[str | dict[str, Any]] = [content]
        for key in ("arguments", "content", "text", "output"):
            if content.get(key) is not None:
                candidates.extend(_report_candidates(content[key]))
        for value in content.values():
            if isinstance(value, (dict, list)):
                candidates.extend(_report_candidates(value))
        return candidates
    if isinstance(content, (list, tuple)):
        return [item for value in content for item in _report_candidates(value)]
    if content is None:
        return []

    text = str(content)
    try:
        serialized = json.loads(text)
    except json.JSONDecodeError:
        serialized = None
    if isinstance(serialized, (dict, list)):
        return _report_candidates(serialized)
    candidates = [m.group(1) for m in re.finditer(
        r"```(?:json)?\s*(.*?)\s*```", text, re.DOTALL | re.IGNORECASE
    )]
    # A provider may prepend tool-call narration, so inspect every JSON object
    # rather than requiring executive_summary to be its first key.
    candidates.extend(_json_objects_in_text(text))
    return candidates


def _json_objects_in_text(text: str) -> list[str]:
    objects: list[str] = []
    for start, char in enumerate(text):
        if char != "{":
            continue
        depth = 0
        quoted = False
        escaped = False
        for index in range(start, len(text)):
            token = text[index]
            if quoted:
                if escaped:
                    escaped = False
                elif token == "\\":
                    escaped = True
                elif token == '"':
                    quoted = False
                continue
            if token == '"':
                quoted = True
            elif token == "{":
                depth += 1
            elif token == "}":
                depth -= 1
                if depth == 0:
                    objects.append(text[start : index + 1])
                    break
        else:
            # Include a trailing object once; _decode_report_json can safely
            # close a cut-off JSON response for a clean partial report.
            objects.append(text[start:])
    return objects


def _decode_report_json(raw: str | dict[str, Any]) -> dict[str, Any] | None:
    if isinstance(raw, dict):
        return raw
    for candidate in (raw.strip(), _close_truncated_json(raw.strip())):
        if not candidate:
            continue
        try:
            parsed = json.loads(candidate)
        except json.JSONDecodeError:
            continue
        if isinstance(parsed, dict):
            return parsed
    return None


def _close_truncated_json(raw: str) -> str:
    """Conservatively close an unterminated JSON object/array from a cutoff."""
    if not raw.startswith("{"):
        return raw
    stack: list[str] = []
    quoted = False
    escaped = False
    for token in raw:
        if quoted:
            if escaped:
                escaped = False
            elif token == "\\":
                escaped = True
            elif token == '"':
                quoted = False
            continue
        if token == '"':
            quoted = True
        elif token in "{[":
            stack.append("}" if token == "{" else "]")
        elif token in "}]" and stack and token == stack[-1]:
            stack.pop()
    if escaped:
        raw = raw[:-1]
    if quoted:
        raw += '"'
    return raw + "".join(reversed(stack))


def _looks_like_report(data: dict[str, Any] | None) -> bool:
    return bool(data and {"executive_summary", "key_findings", "recommendations"} & data.keys())


def _clean_report(data: dict[str, Any]) -> dict[str, Any]:
    """Keep the full useful payload while making ScoutReport fields predictable."""
    report = dict(data)
    report["executive_summary"] = str(report.get("executive_summary") or "")[:4000]
    for field in ("key_findings", "recommendations", "must_ship", "risks", "citations", "next_actions"):
        value = report.get(field, [])
        report[field] = value if isinstance(value, list) else [str(value)]
    try:
        report["confidence"] = max(0.0, min(1.0, float(report.get("confidence", 0.6))))
    except (TypeError, ValueError):
        report["confidence"] = 0.6
    return report


def _is_schema_error(exc: Exception) -> bool:
    message = str(exc).lower()
    return "output_schema" in message or "response_format" in message or "json_schema" in message


def _is_provider_failure_report(report: dict[str, Any]) -> bool:
    summary = (report.get("executive_summary") or "").strip().lower()
    if not summary:
        return not report.get("key_findings") and not report.get("recommendations")
    if report.get("key_findings") or report.get("recommendations"):
        return False
    return any(marker in summary for marker in ("connection error", "timed out", "timeout", "network error"))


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
