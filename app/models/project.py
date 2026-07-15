from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class ProjectProfile(BaseModel):
    id: str
    repo_url: str | None = None
    demo_url: str | None = None
    title: str = ""
    summary: str = ""
    problem_space: str = ""
    target_users: list[str] = Field(default_factory=list)
    tech_stack: list[str] = Field(default_factory=list)
    model_usage: list[str] = Field(default_factory=list)
    novelty_tags: list[str] = Field(default_factory=list)
    maturity_level: Literal[
        "idea", "prototype", "mvp", "production-ready", "unknown"
    ] = "unknown"
    demo_readiness: float = Field(default=0.0, ge=0.0, le=1.0)
    artifacts_available: list[str] = Field(default_factory=list)
    pitch_text: str = ""
    readme_text: str = ""
    metadata: dict[str, Any] = Field(default_factory=dict)
