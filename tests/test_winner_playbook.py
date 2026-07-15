from app.models.project import ProjectProfile
from app.services.seed_data import ensure_seed_data
from app.services.winner_playbook import build_playbook, find_past_related, winners_from_submissions
from app.storage.db import init_db
from app.storage.repositories import Repository


def test_find_past_edition_for_ai_agents(tmp_path):
    repo = Repository(init_db(tmp_path / "w.db"))
    ensure_seed_data(repo)
    target = repo.get_hackathon("devpost-ai-agents-2026")
    assert target is not None
    related = find_past_related(target, repo.list_hackathons(), include_similar=True)
    ids = {r["hackathon_id"] for r in related}
    assert "devpost-ai-agents-2025" in ids
    past = next(r for r in related if r["hackathon_id"] == "devpost-ai-agents-2025")
    assert past["relation"] == "past_edition"
    assert past["similarity"] == 1.0


def test_list_winners_seeded(tmp_path):
    repo = Repository(init_db(tmp_path / "w2.db"))
    ensure_seed_data(repo)
    winners = winners_from_submissions(repo.list_submissions("devpost-ai-agents-2025"))
    assert len(winners) >= 3
    assert winners[0].placement == 1
    assert winners[0].award


def test_build_playbook_for_hackscout_style_project(tmp_path):
    repo = Repository(init_db(tmp_path / "w3.db"))
    ensure_seed_data(repo)
    project = ProjectProfile(
        id="proj-playbook",
        title="HackScout",
        summary="MCP server that ranks hackathons and mines public competitor dynamics",
        problem_space="hackathon discovery and competitive positioning",
        tech_stack=["python", "fastmcp", "mcp", "agents"],
        novelty_tags=["mcp", "hackathon", "agents", "fit score"],
        maturity_level="mvp",
        demo_readiness=0.7,
        artifacts_available=["github repo", "write-up"],
        pitch_text="Help builders win hackathons with fit scoring and gallery intel.",
        demo_url="https://example.com/hackscout",
    )
    repo.upsert_project(project)
    target = repo.get_hackathon("devpost-ai-agents-2026")
    assert target is not None
    related = find_past_related(target, repo.list_hackathons())
    winners_by = {
        r["hackathon_id"]: winners_from_submissions(repo.list_submissions(r["hackathon_id"]))
        for r in related
    }
    playbook = build_playbook(project, target, related, winners_by)
    assert playbook["winner_patterns"]["winner_count"] >= 3
    assert playbook["winning_strategy"]["playbook_steps"]
    assert playbook["winning_strategy"]["heavy_inspo_from"]
    # Missing demo video vs historical winner polish bar
    assert "demo video" in playbook["winning_strategy"]["must_ship_before_submit"] or (
        "demo video" in playbook["project_vs_winners"]["polish_gaps_vs_winners"]
    )
