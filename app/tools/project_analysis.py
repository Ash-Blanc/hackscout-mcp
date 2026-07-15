from __future__ import annotations

from typing import Any

from app.services.project_analyzer import analyze_project_inputs, derive_profile_fields
from app.services.seed_data import ensure_seed_data
from app.storage.repositories import Repository


def _repo() -> Repository:
    repo = Repository()
    ensure_seed_data(repo)
    return repo


def register(mcp) -> None:
    @mcp.tool
    async def analyze_project(
        repo_url: str | None = None,
        demo_url: str | None = None,
        pitch_text: str | None = None,
        readme_text: str | None = None,
    ) -> dict[str, Any]:
        """Analyze a project from repo/demo/pitch/README and store a ProjectProfile.

        Returns project_id for use with scoring and competitor tools.
        """
        try:
            profile = await analyze_project_inputs(
                repo_url=repo_url,
                demo_url=demo_url,
                pitch_text=pitch_text,
                readme_text=readme_text,
            )
        except ValueError as exc:
            return {"ok": False, "error": str(exc)}

        repo = _repo()
        repo.upsert_project(profile)
        return {
            "ok": True,
            "project_id": profile.id,
            "profile": profile.model_dump(mode="json"),
        }

    @mcp.tool
    def derive_project_profile(project_id: str) -> dict[str, Any]:
        """Re-derive structured features for an existing stored project profile."""
        repo = _repo()
        project = repo.get_project(project_id)
        if not project:
            return {"ok": False, "error": f"Unknown project_id: {project_id}"}
        updated = derive_profile_fields(project)
        repo.upsert_project(updated)
        return {
            "ok": True,
            "project_id": updated.id,
            "profile": updated.model_dump(mode="json"),
        }
