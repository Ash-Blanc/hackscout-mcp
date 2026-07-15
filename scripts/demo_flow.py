#!/usr/bin/env python3
"""Offline demo of the core HackScout loop (no MCP client required)."""

from __future__ import annotations

import asyncio
import json

from app.services.project_analyzer import analyze_project_inputs
from app.services.ranking import rank_targets
from app.services.seed_data import ensure_seed_data
from app.storage.repositories import Repository


async def main() -> None:
    repo = Repository()
    ensure_seed_data(repo)

    project = await analyze_project_inputs(
        pitch_text=(
            "HackScout MCP helps builders with an existing project find the best "
            "hackathons, pick sponsor tracks, and differentiate using public Devpost galleries. "
            "Built with Python, FastMCP, and lightweight embeddings."
        ),
        demo_url="https://example.com/hackscout",
    )
    repo.upsert_project(project)
    print("project_id:", project.id)
    print("profile:", json.dumps(project.model_dump(mode="json"), indent=2)[:800], "...\n")

    hackathons = repo.list_hackathons()
    subs = {h.id: repo.list_submissions(h.id) for h in hackathons}
    ranked = rank_targets(project, hackathons, subs, top_k=5)
    print("Top targets:")
    for s in ranked:
        h = repo.get_hackathon(s.hackathon_id)
        print(f"  {s.overall_score:.0%}  {h.title if h else s.hackathon_id}  track={s.track_id}")
        print(f"     {s.explanation}")

    top = ranked[0]
    print("\nDifferentiation vs", top.hackathon_id)
    # Use ranking nearest competitors from metadata
    print(json.dumps(top.metadata.get("nearest_competitors"), indent=2))


if __name__ == "__main__":
    asyncio.run(main())
