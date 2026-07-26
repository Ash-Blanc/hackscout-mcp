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
    # ── Innovation metrics (Round 1+) ──
    judge_attention_capture: float = Field(default=0.0, ge=0.0, le=1.0)
    innovation_density: float = Field(default=0.0, ge=0.0, le=1.0)
    technical_leverage_index: float = Field(default=0.0, ge=0.0, le=1.0)
    sponsor_resonance_score: float = Field(default=0.0, ge=0.0, le=1.0)
    competitive_moat_depth: float = Field(default=0.0, ge=0.0, le=1.0)
    delivery_velocity: float = Field(default=0.0, ge=0.0, le=1.0)
    gallery_saturation_index: float = Field(default=0.0, ge=0.0, le=1.0)
    track_opportunism_ratio: float = Field(default=0.0, ge=0.0, le=1.0)
    sponsor_mission_alignment: float = Field(default=0.0, ge=0.0, le=1.0)
    polish_to_promise_ratio: float = Field(default=0.0, ge=0.0, le=1.0)
    innovation_index: float = Field(default=0.0, ge=0.0, le=1.0)
    explanation: str = ""
    reasons: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)
    missing_requirements: list[str] = Field(default_factory=list)
    pitch_reframing: str = ""
    confidence: float = Field(default=0.7, ge=0.0, le=1.0)
    metadata: dict[str, Any] = Field(default_factory=dict)
