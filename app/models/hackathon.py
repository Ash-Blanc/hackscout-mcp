from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class Track(BaseModel):
    id: str
    hackathon_id: str
    name: str
    sponsor: str | None = None
    requirements: list[str] = Field(default_factory=list)
    prize: str | None = None
    keywords: list[str] = Field(default_factory=list)


class Hackathon(BaseModel):
    id: str
    title: str
    host_platform: str = "unknown"
    url: str
    status: Literal["upcoming", "ongoing", "ended"] = "upcoming"
    online_offline: Literal["online", "offline", "hybrid", "any"] = "online"
    location: str | None = None
    start_at: datetime | None = None
    end_at: datetime | None = None
    submission_deadline: datetime | None = None
    eligibility: list[str] = Field(default_factory=list)
    themes: list[str] = Field(default_factory=list)
    prizes: list[str] = Field(default_factory=list)
    rules_text: str = ""
    judging_criteria: list[str] = Field(default_factory=list)
    tracks: list[Track] = Field(default_factory=list)
    artifact_requirements: list[str] = Field(default_factory=list)
    public_gallery_url: str | None = None
    source_last_checked_at: datetime | None = None
    prize_total_usd: int | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
