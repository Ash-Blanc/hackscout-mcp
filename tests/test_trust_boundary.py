from datetime import datetime, timedelta, timezone

import asyncio

from app.models.hackathon import Hackathon
from app.services.seed_data import ensure_seed_data
from app.services.tinyfish_client import TinyFishClient
from app.services.url_verification import verify_public_hackathon_url
from app.storage.db import init_db
from app.storage.repositories import Repository
from app.tools.discovery import _search_candidates


def test_seed_records_are_explicit_demo_data(tmp_path):
    repo = Repository(init_db(tmp_path / "trust.db"))
    ensure_seed_data(repo)

    record = repo.get_hackathon("devpost-ai-agents-2026")
    assert record is not None
    assert record.source_kind == "demo"
    assert record.verification_status == "demo"
    assert not record.is_live_discoverable(72)


def test_only_recent_verified_records_are_live_discoverable():
    now = datetime.now(timezone.utc)
    live = Hackathon(
        id="verified-event",
        title="Verified Event",
        url="https://example.com/event",
        status="upcoming",
        source_kind="ingested",
        verification_status="verified",
        verified_at=now - timedelta(hours=1),
    )
    stale = live.model_copy(update={"verified_at": now - timedelta(hours=73)})

    assert live.is_live_discoverable(72)
    assert not stale.is_live_discoverable(72)


def test_url_verifier_rejects_local_url_without_requesting_it():
    result = asyncio.run(verify_public_hackathon_url("http://localhost:8000/hackathon"))

    assert not result["ok"]
    assert result["error"] == "Local URLs cannot be verified"


def test_url_verifier_rejects_private_ip_address():
    result = asyncio.run(verify_public_hackathon_url("http://127.0.0.1/hackathon"))

    assert not result["ok"]
    assert result["error"] == "URL resolves to a non-public network address"


def test_discovery_candidates_only_accept_documented_search_fields():
    candidates = _search_candidates(
        [
            {"title": "One", "snippet": "First", "url": "https://example.com/one"},
            {"title": "Duplicate", "url": "https://example.com/one"},
            {"title": "No URL"},
            "not an object",
        ]
    )

    assert candidates == [
        {"title": "One", "snippet": "First", "url": "https://example.com/one"}
    ]


def test_tinyfish_client_uses_documented_hosts_and_api_key_header():
    client = TinyFishClient(api_key="test-key")

    assert client.search_base_url == "https://api.search.tinyfish.ai"
    assert client.fetch_base_url == "https://api.fetch.tinyfish.ai"
    assert client.agent_base_url == "https://agent.tinyfish.ai"
    assert client._headers()["X-API-Key"] == "test-key"
