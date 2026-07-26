import asyncio
from datetime import datetime, timezone

from app.models.hackathon import Hackathon
from app.models.submission import PublicSubmission
from app.services import gallery_extraction as gallery


def _hackathon() -> Hackathon:
    return Hackathon(
        id="ended-event",
        title="Ended event",
        url="https://example.devpost.com",
        public_gallery_url="https://example.devpost.com/project-gallery",
        status="ended",
        source_kind="verified",
        verification_status="verified",
    )


class FakeRepo:
    def __init__(self) -> None:
        now = datetime.now(timezone.utc)
        self.submissions = [
            PublicSubmission(
                id="old-cache",
                hackathon_id="ended-event",
                title="Old cached project",
                first_seen_at=now,
                last_seen_at=now,
            )
        ]

    def list_submissions(self, hackathon_id: str):
        return list(self.submissions)

    def upsert_submission(self, submission: PublicSubmission):
        self.submissions.append(submission)


def test_parse_devpost_gallery_markdown_deduplicates_and_ignores_generic_links():
    markdown = """
    [Build a Dog App](https://sample.devpost.com/software/dog-app)
    [Build a Dog App](https://sample.devpost.com/software/dog-app)
    [View project](https://sample.devpost.com/software/ignored)
    [Another Project](https://devpost.com/software/another-project)
    """

    parsed = gallery._parse_devpost_gallery_markdown(markdown)

    assert [item["title"] for item in parsed] == ["Build a Dog App", "Another Project"]
    assert parsed[0]["demo_url"].endswith("/dog-app")


def test_live_empty_gallery_never_returns_old_cached_records(monkeypatch):
    class EmptyTinyFish:
        enabled = True

        async def extract_gallery(self, *_args, **_kwargs):
            return {"ok": True, "submissions": []}

    class EmptyFirecrawl:
        enabled = True

        async def scrape(self, _url):
            return {"ok": True, "markdown": "# No projects yet"}

    monkeypatch.setattr(gallery, "TinyFishClient", EmptyTinyFish)
    monkeypatch.setattr(gallery, "FirecrawlClient", EmptyFirecrawl)

    result = asyncio.run(gallery.extract_submissions_for_hackathon(FakeRepo(), _hackathon()))

    assert result["ok"] is True
    assert result["source"] == "live_empty"
    assert result["count"] == 0
    assert result["submissions"] == []
    assert "no project cards" in result["message"]


def test_live_extractor_exceptions_are_structured_not_raised(monkeypatch):
    class BrokenTinyFish:
        enabled = True

        async def extract_gallery(self, *_args, **_kwargs):
            raise OSError("temporary DNS failure")

    class BrokenFirecrawl:
        enabled = True

        async def scrape(self, _url):
            raise OSError("bad endpoint")

    monkeypatch.setattr(gallery, "TinyFishClient", BrokenTinyFish)
    monkeypatch.setattr(gallery, "FirecrawlClient", BrokenFirecrawl)

    result = asyncio.run(gallery.extract_submissions_for_hackathon(FakeRepo(), _hackathon()))

    assert result["ok"] is False
    assert result["source"] == "none"
    assert result["cached_submission_count"] == 1
    assert "failed" in result["error"].lower()


def test_invalid_gallery_url_returns_structured_error():
    hackathon = _hackathon()
    hackathon.public_gallery_url = "devpost.com/project-gallery"

    result = asyncio.run(gallery.extract_submissions_for_hackathon(FakeRepo(), hackathon))

    assert result["ok"] is False
    assert result["source"] == "none"
    assert "valid" in result["error"].lower()
