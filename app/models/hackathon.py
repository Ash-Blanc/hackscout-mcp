from __future__ import annotations

from datetime import datetime, timedelta, timezone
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
    status: Literal["upcoming", "ongoing", "ended", "unknown"] = "unknown"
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
    source_kind: Literal["demo", "ingested", "verified", "legacy"] = "legacy"
    verification_status: Literal["demo", "unverified", "verified", "failed"] = "unverified"
    verified_at: datetime | None = None
    verification: dict[str, Any] = Field(default_factory=dict)
    prize_total_usd: int | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)

    def is_live_discoverable(self, max_age_hours: int) -> bool:
        """Whether this record is safe to present as a current opportunity."""
        if self.source_kind == "demo" or self.verification_status != "verified":
            return False
        if self.status not in {"upcoming", "ongoing"} or not self.verified_at:
            return False
        checked_at = self.verified_at
        if checked_at.tzinfo is None:
            checked_at = checked_at.replace(tzinfo=timezone.utc)
        return checked_at >= datetime.now(timezone.utc) - timedelta(hours=max_age_hours)
