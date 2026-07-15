from app.models.hackathon import Hackathon, Track
from app.models.project import ProjectProfile
from app.services.ranking import rank_targets, score_project_against_hackathon
from app.services.seed_data import SEED_HACKATHONS, SEED_SUBMISSIONS, ensure_seed_data
from app.storage.db import init_db
from app.storage.repositories import Repository


def test_seed_and_search_roundtrip(tmp_path):
    db = tmp_path / "t.db"
    conn = init_db(db)
    repo = Repository(conn)
    stats = ensure_seed_data(repo)
    assert stats["hackathons_total"] >= 5
    assert len(repo.list_hackathons()) >= 5


def test_ai_project_ranks_ai_hackathon_high():
    project = ProjectProfile(
        id="proj-test",
        title="HackScout",
        summary="MCP server that ranks hackathons and analyzes public competitor galleries",
        problem_space="hackathon discovery and competitive positioning",
        tech_stack=["python", "fastmcp", "mcp", "agents"],
        novelty_tags=["mcp", "hackathon", "fit score", "competitor"],
        maturity_level="mvp",
        demo_readiness=0.8,
        artifacts_available=["github repo", "write-up", "live demo"],
        pitch_text="Help builders pick the best hackathon track using public gallery intel.",
    )
    hackathons = SEED_HACKATHONS
    subs = {}
    for s in SEED_SUBMISSIONS:
        subs.setdefault(s.hackathon_id, []).append(s)
    ranked = rank_targets(project, hackathons, subs, top_k=5)
    assert ranked
    assert ranked[0].hackathon_id in {
        "devpost-ai-agents-2026",
        "dorahacks-open-source-ai-2026",
    }
    assert ranked[0].overall_score > 0.45


def test_fit_score_has_explanation():
    project = ProjectProfile(
        id="p1",
        title="GridOpt",
        summary="IoT energy optimization",
        tech_stack=["python", "iot"],
        novelty_tags=["energy"],
        maturity_level="prototype",
        demo_readiness=0.5,
        problem_space="energy optimization",
    )
    h = next(x for x in SEED_HACKATHONS if x.id == "devpost-climate-tech-2026")
    score = score_project_against_hackathon(project, h, [])
    assert 0 <= score.overall_score <= 1
    assert score.explanation
    assert score.reasons
