from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

AgentMode = Literal["quick", "deep", "oracle"]


@dataclass
class AgentSpec:
    id: str
    name: str
    description: str
    modes: tuple[str, ...]
    required: tuple[str, ...]  # subset of project_id, hackathon_id
    optional: tuple[str, ...] = ()
    capabilities: tuple[str, ...] = ()
    inspiration: str = (
        "Nia pattern: specialized agent with scoped tools, modes, and cited output"
    )


def normalize_mode(mode: str, supported: tuple[str, ...]) -> str:
    """Map oracle→deep when an agent doesn't implement oracle itself."""
    if mode in supported:
        return mode
    if mode == "oracle" and "deep" in supported:
        return "deep"
    if "quick" in supported:
        return "quick"
    return supported[0]


@dataclass
class AgentEvent:
    phase: str
    tool: str
    status: str = "ok"
    detail: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "phase": self.phase,
            "tool": self.tool,
            "status": self.status,
            "detail": self.detail,
        }


@dataclass
class Citation:
    kind: str  # hackathon | submission | winner | project | rule
    ref_id: str
    title: str
    note: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind,
            "ref_id": self.ref_id,
            "title": self.title,
            "note": self.note,
        }
