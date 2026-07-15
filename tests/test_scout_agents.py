import asyncio

from app.agents.runtime import run_scout_agent
from app.models.project import ProjectProfile
from app.services.seed_data import ensure_seed_data
from app.storage.db import init_db
from app.storage.repositories import Repository


def _repo(tmp_path):
    repo = Repository(init_db(tmp_path / "scout.db"))
    ensure_seed_data(repo)
    return repo


def _project(repo: Repository) -> ProjectProfile:
    project = ProjectProfile(
        id="proj-scout",
        title="HackScout",
        summary="MCP server for hackathon fit scoring and winner playbooks",
        problem_space="hackathon discovery and competitive positioning",
        tech_stack=["python", "fastmcp", "mcp", "agents"],
        novelty_tags=["mcp", "hackathon", "agents"],
        maturity_level="mvp",
        demo_readiness=0.7,
        artifacts_available=["github repo", "write-up"],
        pitch_text="Help builders win with fit scoring and past-winner intel.",
        demo_url="https://example.com/hackscout",
    )
    repo.upsert_project(project)
    return project


def test_run_winner_coach(tmp_path):
    repo = _repo(tmp_path)
    project = _project(repo)

    result = asyncio.run(
        run_scout_agent(
            "winner_coach",
            goal="Steal patterns from past winners",
            mode="deep",
            project_id=project.id,
            hackathon_id="devpost-ai-agents-2026",
            repo=repo,
            force_deterministic=True,
        )
    )
    assert result["ok"]
    assert result["engine"] == "deterministic"
    assert result["run_id"]
    assert result["events"]
    assert any(c["kind"] == "winner" for c in result["citations"])
    assert result["report"]["heavy_inspo_from"]
    assert repo.get_scout_run(result["run_id"]) is not None


def test_submission_advisor_oracle(tmp_path):
    repo = _repo(tmp_path)
    project = _project(repo)

    result = asyncio.run(
        run_scout_agent(
            "submission_advisor",
            goal="Maximize win probability",
            mode="oracle",
            project_id=project.id,
            hackathon_id="devpost-ai-agents-2026",
            repo=repo,
            force_deterministic=True,
        )
    )
    assert result["ok"]
    assert result["agent"]["id"] == "submission_advisor"
    phases = result["report"]["phases"]
    assert phases["fit"]
    assert phases["winners"]
    assert phases["gallery"]
    assert result["report"]["submission_plan"]["checklist"]
    assert any(e["phase"] == "SYNTHESIZE" for e in result["events"])
    assert repo.get_scout_run(result["run_id"]) is not None


def test_agno_factory_builds_without_network(monkeypatch):
    """Factory should construct Agno Agent/Team objects (no LLM call)."""
    from app.config import settings

    monkeypatch.setattr(settings, "agno_model_provider", "azure_openai")
    monkeypatch.setattr(settings, "agno_model_id", "gpt-4.1-nano")
    monkeypatch.setattr(settings, "azure_openai_api_key", "test-key")
    monkeypatch.setattr(settings, "azure_openai_endpoint", "https://example.openai.azure.com/")
    monkeypatch.setattr(settings, "azure_openai_deployment", "gpt-4.1-nano")

    from app.agents.factory import build_agent, build_opportunity_scout
    from app.agents.models import LATENCY_MODELS, build_model

    model = build_model()
    assert model.id == "gpt-4.1-nano"
    assert "gpt-4.1-nano" in LATENCY_MODELS

    scout = build_opportunity_scout()
    assert scout.name == "Opportunity Scout"
    assert scout.tools
    team = build_agent("submission_advisor")
    assert team.name == "Submission Advisor"
    assert len(team.members) == 4


def test_openrouter_and_openai_compatible_builders(monkeypatch):
    from app.config import settings
    from app.agents.models import build_model, list_providers, normalize_provider

    assert normalize_provider("custom") == "openai_compatible"
    assert any(p["id"] == "openrouter" for p in list_providers())

    monkeypatch.setattr(settings, "agno_model_provider", "openrouter")
    monkeypatch.setattr(settings, "agno_model_id", "openai/gpt-4.1-nano")
    monkeypatch.setattr(settings, "openrouter_api_key", "sk-or-test")
    or_model = build_model()
    assert or_model.id == "openai/gpt-4.1-nano"
    assert or_model.provider == "OpenRouter"

    monkeypatch.setattr(settings, "agno_model_provider", "openai_compatible")
    monkeypatch.setattr(settings, "agno_model_id", "llama3.1")
    monkeypatch.setattr(settings, "openai_compatible_base_url", "http://localhost:11434/v1")
    monkeypatch.setattr(settings, "openai_compatible_api_key", "ollama")
    compat = build_model()
    assert compat.id == "llama3.1"
    assert str(compat.base_url).rstrip("/") == "http://localhost:11434/v1"
