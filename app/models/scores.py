from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class FitScore(BaseModel):
    project_id: str
    hackathon_id: str
    track_id: str | None = None
    overall_score: float = Field(ge=0.0, le=1.0)
    theme_match_score: float = Field(ge=0.0, le=1.0)
    stack_match_score: float = Field(ge=0.0, le=1.0)
    feasibility_score: float = Field(ge=0.0, le=1.0)
    novelty_score: float = Field(ge=0.0, le=1.0)
    sponsor_fit_score: float = Field(ge=0.0, le=1.0)
    competitive_pressure_score: float = Field(ge=0.0, le=1.0)
    explanation: str = ""
    reasons: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)
    missing_requirements: list[str] = Field(default_factory=list)
    pitch_reframing: str = ""
    confidence: float = Field(default=0.7, ge=0.0, le=1.0)
    metadata: dict[str, Any] = Field(default_factory=dict)
