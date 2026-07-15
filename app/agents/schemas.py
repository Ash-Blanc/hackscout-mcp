from __future__ import annotations

from pydantic import BaseModel, Field


class ScoutReport(BaseModel):
    """Structured report returned by specialized scout agents."""

    executive_summary: str = Field(description="1-3 sentence summary of findings")
    go_no_go: str | None = Field(
        default=None, description="go | maybe | no-go when evaluating a target"
    )
    overall_score: float | None = Field(default=None, ge=0.0, le=1.0)
    key_findings: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)
    must_ship: list[str] = Field(
        default_factory=list, description="Artifacts or prep items before submit"
    )
    risks: list[str] = Field(default_factory=list)
    citations: list[str] = Field(
        default_factory=list,
        description="hackathon_id / winner titles / submission titles referenced",
    )
    confidence: float = Field(default=0.6, ge=0.0, le=1.0)
    next_actions: list[str] = Field(default_factory=list)
