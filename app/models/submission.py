from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class PublicSubmission(BaseModel):
    id: str
    hackathon_id: str
    title: str
    tagline: str = ""
    description: str = ""
    team_name: str | None = None
    urls: list[str] = Field(default_factory=list)
    video_url: str | None = None
    repo_url: str | None = None
    selected_tracks: list[str] = Field(default_factory=list)
    sponsor_mentions: list[str] = Field(default_factory=list)
    extracted_topics: list[str] = Field(default_factory=list)
    embedding: list[float] = Field(default_factory=list)
    first_seen_at: datetime | None = None
    last_seen_at: datetime | None = None
    polish_signals: dict[str, bool] = Field(default_factory=dict)
    # Winner / award fields (past editions)
    is_winner: bool = False
    award: str | None = None
    placement: int | None = None
    win_signals: list[str] = Field(default_factory=list)
    judge_notes: str = ""
    metadata: dict[str, Any] = Field(default_factory=dict)
