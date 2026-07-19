from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.models.hackathon import Hackathon, Track
from app.models.submission import PublicSubmission
from app.services.embeddings import embed_text
from app.storage.repositories import Repository


def _utc(days_from_now: int, hour: int = 23) -> datetime:
    base = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    return base + timedelta(days=days_from_now, hours=hour - base.hour)


SEED_HACKATHONS: list[Hackathon] = [
    Hackathon(
        id="devpost-ai-agents-2026",
        title="AI Agents Global Hackathon",
        host_platform="devpost",
        url="https://ai-agents-global.devpost.com/",
        status="ongoing",
        online_offline="online",
        location="Worldwide",
        start_at=_utc(-10),
        end_at=_utc(12),
        submission_deadline=_utc(12),
        eligibility=["Individuals and teams up to 4", "Open worldwide"],
        themes=["ai agents", "mcp", "tool use", "automation", "llm"],
        prizes=["$25,000 Grand Prize", "$5,000 Best Agent UX", "Sponsor cloud credits"],
        prize_total_usd=40000,
        rules_text=(
            "Build an AI agent that uses tools to complete a real workflow. "
            "Submissions need a demo video, public repo, and written write-up."
        ),
        judging_criteria=[
            "Impact",
            "Technical complexity",
            "Demo quality",
            "Novelty of agent design",
        ],
        artifact_requirements=["demo video", "github repo", "write-up", "live demo"],
        public_gallery_url="https://ai-agents-global.devpost.com/project-gallery",
        tracks=[
            Track(
                id="devpost-ai-agents-2026-mcp",
                hackathon_id="devpost-ai-agents-2026",
                name="Best MCP / Tool-Using Agent",
                sponsor="Anthropic",
                prize="$5,000",
                keywords=["mcp", "tools", "agents", "claude", "cursor"],
                requirements=["Uses an MCP server or tool protocol", "Working demo"],
            ),
            Track(
                id="devpost-ai-agents-2026-devtools",
                hackathon_id="devpost-ai-agents-2026",
                name="Developer Productivity",
                sponsor="GitHub",
                prize="$3,000",
                keywords=["developer tools", "code", "ci", "productivity"],
                requirements=["Helps software builders ship faster"],
            ),
            Track(
                id="devpost-ai-agents-2026-general",
                hackathon_id="devpost-ai-agents-2026",
                name="General",
                keywords=["ai", "agents", "automation"],
            ),
        ],
        metadata={
            "series_id": "ai-agents-global",
            "edition_year": 2026,
            "prior_edition_id": "devpost-ai-agents-2025",
        },
    ),
    # Past edition — primary Winner Playbook source for the 2026 AI Agents event
    Hackathon(
        id="devpost-ai-agents-2025",
        title="AI Agents Global Hackathon 2025",
        host_platform="devpost",
        url="https://ai-agents-global-2025.devpost.com/",
        status="ended",
        online_offline="online",
        location="Worldwide",
        start_at=_utc(-400),
        end_at=_utc(-380),
        submission_deadline=_utc(-380),
        eligibility=["Individuals and teams up to 4", "Open worldwide"],
        themes=["ai agents", "tool use", "automation", "llm", "mcp"],
        prizes=["$20,000 Grand Prize", "$4,000 Best Tool-Using Agent"],
        prize_total_usd=32000,
        rules_text="Build an agent with real tool use. Winners announced publicly.",
        judging_criteria=[
            "Impact",
            "Technical complexity",
            "Demo quality",
            "Novelty of agent design",
        ],
        artifact_requirements=["demo video", "github repo", "write-up", "live demo"],
        public_gallery_url="https://ai-agents-global-2025.devpost.com/project-gallery",
        tracks=[
            Track(
                id="devpost-ai-agents-2025-tools",
                hackathon_id="devpost-ai-agents-2025",
                name="Best Tool-Using Agent",
                sponsor="Anthropic",
                prize="$4,000",
                keywords=["tools", "agents", "mcp", "claude"],
            ),
            Track(
                id="devpost-ai-agents-2025-devtools",
                hackathon_id="devpost-ai-agents-2025",
                name="Developer Productivity",
                sponsor="GitHub",
                keywords=["developer tools", "code", "productivity"],
            ),
            Track(
                id="devpost-ai-agents-2025-general",
                hackathon_id="devpost-ai-agents-2025",
                name="General",
                keywords=["ai", "agents"],
            ),
        ],
        metadata={
            "series_id": "ai-agents-global",
            "edition_year": 2025,
            "next_edition_id": "devpost-ai-agents-2026",
            "winners_announced": True,
        },
    ),
    # Similar ended event (not same series) for cross-event inspo
    Hackathon(
        id="devpost-llm-tools-summit-2025",
        title="LLM Tools Summit Hackathon",
        host_platform="devpost",
        url="https://llm-tools-summit-2025.devpost.com/",
        status="ended",
        online_offline="online",
        location="Worldwide",
        start_at=_utc(-300),
        end_at=_utc(-285),
        submission_deadline=_utc(-285),
        eligibility=["Open worldwide"],
        themes=["llm", "tools", "agents", "developer tools", "mcp"],
        prizes=["$12,000 Grand Prize"],
        prize_total_usd=12000,
        rules_text="Ship a tool-using LLM product with a public demo.",
        judging_criteria=["Impact", "Demo quality", "Technical complexity", "UX"],
        artifact_requirements=["demo video", "github repo", "live demo"],
        public_gallery_url="https://llm-tools-summit-2025.devpost.com/project-gallery",
        tracks=[
            Track(
                id="llm-tools-2025-agents",
                hackathon_id="devpost-llm-tools-summit-2025",
                name="Agent Workflows",
                keywords=["agents", "tools", "workflow"],
            ),
            Track(
                id="llm-tools-2025-dx",
                hackathon_id="devpost-llm-tools-summit-2025",
                name="Developer Experience",
                keywords=["developer tools", "dx", "ide"],
            ),
        ],
        metadata={
            "series_id": "llm-tools-summit",
            "edition_year": 2025,
            "winners_announced": True,
        },
    ),
    Hackathon(
        id="mlh-web3-summer-2026",
        title="MLH Web3 Summer Sprint",
        host_platform="mlh",
        url="https://mlh.io/seasons/2026/events",
        status="upcoming",
        online_offline="hybrid",
        location="Global + regional hubs",
        start_at=_utc(5),
        end_at=_utc(7),
        submission_deadline=_utc(7),
        eligibility=["Students", "Recent grads within 1 year"],
        themes=["web3", "crypto", "defi", "onchain", "solidity"],
        prizes=["$10,000 in crypto prizes", "Mentor office hours"],
        prize_total_usd=10000,
        rules_text="Must be student-led. Projects should include an onchain component.",
        judging_criteria=["Innovation", "Technical implementation", "Presentation"],
        artifact_requirements=["github repo", "demo video"],
        public_gallery_url=None,
        tracks=[
            Track(
                id="mlh-web3-summer-2026-defi",
                hackathon_id="mlh-web3-summer-2026",
                name="DeFi Utilities",
                sponsor="Ethereum Foundation",
                keywords=["defi", "solidity", "wallet", "onchain"],
            ),
            Track(
                id="mlh-web3-summer-2026-social",
                hackathon_id="mlh-web3-summer-2026",
                name="Onchain Social",
                keywords=["social", "identity", "nft"],
            ),
        ],
    ),
    Hackathon(
        id="devpost-climate-tech-2026",
        title="Climate Tech Build Challenge",
        host_platform="devpost",
        url="https://climate-tech-build.devpost.com/",
        status="upcoming",
        online_offline="online",
        location="Worldwide",
        start_at=_utc(3),
        end_at=_utc(20),
        submission_deadline=_utc(20),
        eligibility=["Open to all"],
        themes=["climate", "sustainability", "energy", "carbon", "iot"],
        prizes=["$15,000 Grand Prize", "Partner API credits"],
        prize_total_usd=15000,
        rules_text="Projects must address a measurable climate or sustainability outcome.",
        judging_criteria=["Potential impact", "Feasibility", "Data quality", "UX"],
        artifact_requirements=["demo video", "impact write-up", "github repo"],
        public_gallery_url="https://climate-tech-build.devpost.com/project-gallery",
        tracks=[
            Track(
                id="climate-energy",
                hackathon_id="devpost-climate-tech-2026",
                name="Clean Energy",
                sponsor="Schneider Electric",
                keywords=["energy", "grid", "iot", "optimization"],
            ),
            Track(
                id="climate-carbon",
                hackathon_id="devpost-climate-tech-2026",
                name="Carbon Intelligence",
                keywords=["carbon", "emissions", "measurement", "ai"],
            ),
        ],
        metadata={
            "series_id": "climate-tech-build",
            "edition_year": 2026,
            "prior_edition_id": "devpost-climate-tech-2025",
        },
    ),
    Hackathon(
        id="devpost-climate-tech-2025",
        title="Climate Tech Build Challenge 2025",
        host_platform="devpost",
        url="https://climate-tech-build-2025.devpost.com/",
        status="ended",
        online_offline="online",
        location="Worldwide",
        start_at=_utc(-360),
        end_at=_utc(-340),
        submission_deadline=_utc(-340),
        eligibility=["Open to all"],
        themes=["climate", "sustainability", "energy", "carbon", "iot"],
        prizes=["$12,000 Grand Prize"],
        prize_total_usd=12000,
        rules_text="Projects must address a measurable climate outcome. Winners public.",
        judging_criteria=["Potential impact", "Feasibility", "Data quality", "UX"],
        artifact_requirements=["demo video", "impact write-up", "github repo"],
        public_gallery_url="https://climate-tech-build-2025.devpost.com/project-gallery",
        tracks=[
            Track(
                id="climate-2025-energy",
                hackathon_id="devpost-climate-tech-2025",
                name="Clean Energy",
                keywords=["energy", "grid", "iot"],
            ),
            Track(
                id="climate-2025-carbon",
                hackathon_id="devpost-climate-tech-2025",
                name="Carbon Intelligence",
                keywords=["carbon", "emissions", "ai"],
            ),
        ],
        metadata={
            "series_id": "climate-tech-build",
            "edition_year": 2025,
            "next_edition_id": "devpost-climate-tech-2026",
            "winners_announced": True,
        },
    ),
    Hackathon(
        id="luma-local-sf-ai-2026",
        title="SF AI Weekend",
        host_platform="luma",
        url="https://lu.ma/sf-ai-weekend-2026",
        status="upcoming",
        online_offline="offline",
        location="San Francisco, CA",
        start_at=_utc(14),
        end_at=_utc(16),
        submission_deadline=_utc(16),
        eligibility=["In-person attendees"],
        themes=["ai", "local", "prototyping", "hardware", "multimodal"],
        prizes=["$5,000", "Studio credits"],
        prize_total_usd=5000,
        rules_text="Must hack on-site. Demo day Sunday evening.",
        judging_criteria=["Wow factor", "Craft", "Usefulness"],
        artifact_requirements=["live demo"],
        tracks=[
            Track(
                id="sf-ai-multimodal",
                hackathon_id="luma-local-sf-ai-2026",
                name="Multimodal Experiences",
                keywords=["vision", "voice", "multimodal", "ux"],
            )
        ],
    ),
    Hackathon(
        id="dorahacks-open-source-ai-2026",
        title="DoraHacks Open Source AI Round",
        host_platform="dorahacks",
        url="https://dorahacks.io/hackathon/open-source-ai",
        status="ongoing",
        online_offline="online",
        location="Worldwide",
        start_at=_utc(-20),
        end_at=_utc(25),
        submission_deadline=_utc(25),
        eligibility=["Open source projects preferred"],
        themes=["open source", "ai infrastructure", "developer tools", "rag", "eval"],
        prizes=["Quadratic funding pool", "Grants"],
        prize_total_usd=30000,
        rules_text="Public repos required. License must be OSI-approved.",
        judging_criteria=["Community value", "Technical depth", "Documentation"],
        artifact_requirements=["github repo", "documentation", "demo"],
        public_gallery_url="https://dorahacks.io/hackathon/open-source-ai/buidl",
        tracks=[
            Track(
                id="dora-infra",
                hackathon_id="dorahacks-open-source-ai-2026",
                name="AI Infra",
                keywords=["rag", "eval", "inference", "mcp", "tooling"],
            ),
            Track(
                id="dora-apps",
                hackathon_id="dorahacks-open-source-ai-2026",
                name="Open Applications",
                keywords=["app", "agents", "open source"],
            ),
        ],
    ),
]


SEED_SUBMISSIONS: list[PublicSubmission] = [
    # --- Past winners: AI Agents Global 2025 ---
    PublicSubmission(
        id="win-agents-2025-1",
        hackathon_id="devpost-ai-agents-2025",
        title="RepoPilot",
        tagline="Agent that turns issues into merged PRs with tool-verified tests",
        description=(
            "Grand-prize agent using tool protocols to read issues, edit code, run CI, "
            "and open PRs. Judges loved the end-to-end reliability metrics."
        ),
        team_name="MergePath",
        urls=["https://repopilot.example"],
        video_url="https://youtube.com/watch?v=win-repopilot",
        repo_url="https://github.com/example/repopilot",
        selected_tracks=["Best Tool-Using Agent"],
        sponsor_mentions=["Anthropic"],
        extracted_topics=["mcp", "agents", "developer tools", "ci", "prs", "tools"],
        polish_signals={
            "video": True,
            "repo": True,
            "live_demo": True,
            "landing_page": True,
        },
        is_winner=True,
        award="Grand Prize",
        placement=1,
        win_signals=[
            "measurable before/after (PR merge rate)",
            "real tool loop not chat-only",
            "crisp 90s demo video",
            "sponsor tool protocol called out",
        ],
        judge_notes="Highest impact + demo quality. Clear reliability eval table.",
    ),
    PublicSubmission(
        id="win-agents-2025-2",
        hackathon_id="devpost-ai-agents-2025",
        title="InboxForge",
        tagline="Support agent that resolves tickets with verified tool actions",
        description=(
            "Second place: agent that triages tickets, searches docs, and executes "
            "safe account tools with an audit trail."
        ),
        team_name="TicketForge",
        video_url="https://youtube.com/watch?v=win-inboxforge",
        repo_url="https://github.com/example/inboxforge",
        selected_tracks=["General"],
        extracted_topics=["agents", "support", "tools", "audit", "rag"],
        polish_signals={"video": True, "repo": True, "live_demo": True},
        is_winner=True,
        award="2nd Place",
        placement=2,
        win_signals=[
            "audit trail for tool actions",
            "narrow high-value workflow",
            "live demo never failed on stage",
        ],
        judge_notes="Strong UX and trust story around tool side-effects.",
    ),
    PublicSubmission(
        id="win-agents-2025-3",
        hackathon_id="devpost-ai-agents-2025",
        title="Shipboard",
        tagline="Dev productivity agent for release checklists and changelog drafts",
        description="Track winner focused on developer release workflows with GitHub tools.",
        team_name="ReleaseOps",
        video_url="https://youtube.com/watch?v=win-shipboard",
        repo_url="https://github.com/example/shipboard",
        selected_tracks=["Developer Productivity"],
        sponsor_mentions=["GitHub"],
        extracted_topics=["developer tools", "release", "changelog", "agents"],
        polish_signals={"video": True, "repo": True, "live_demo": False},
        is_winner=True,
        award="Best Developer Productivity",
        placement=3,
        win_signals=[
            "sponsor API depth",
            "checklist UX judges could understand instantly",
        ],
    ),
    # --- Past winners: LLM Tools Summit 2025 (similar event) ---
    PublicSubmission(
        id="win-llm-tools-2025-1",
        hackathon_id="devpost-llm-tools-summit-2025",
        title="Tooltrace",
        tagline="Observability for LLM tool calls with failure replay",
        description=(
            "Won by making tool-use debuggable: traces, replays, and a judge-friendly "
            "failure gallery."
        ),
        team_name="Tracewright",
        video_url="https://youtube.com/watch?v=win-tooltrace",
        repo_url="https://github.com/example/tooltrace",
        selected_tracks=["Agent Workflows"],
        extracted_topics=["tools", "agents", "observability", "mcp", "eval"],
        polish_signals={
            "video": True,
            "repo": True,
            "live_demo": True,
            "landing_page": True,
        },
        is_winner=True,
        award="Grand Prize",
        placement=1,
        win_signals=[
            "novel eval/observability angle",
            "beautiful live demo",
            "clear ICP (agent builders)",
        ],
    ),
    PublicSubmission(
        id="win-climate-2025-1",
        hackathon_id="devpost-climate-tech-2025",
        title="WattWise",
        tagline="Household energy coach with measurable kWh savings",
        description="Grand prize climate winner with IoT + savings proof dashboard.",
        selected_tracks=["Clean Energy"],
        extracted_topics=["energy", "iot", "savings", "dashboard"],
        polish_signals={"video": True, "repo": True, "live_demo": True},
        is_winner=True,
        award="Grand Prize",
        placement=1,
        win_signals=[
            "quantified impact (kWh saved)",
            "simple demo narrative",
        ],
    ),
    # --- Current-edition public gallery (not winners yet) ---
    PublicSubmission(
        id="sub-agents-1",
        hackathon_id="devpost-ai-agents-2026",
        title="AgentDesk",
        tagline="Desktop agent that files PRs from natural language",
        description=(
            "An MCP-powered coding agent that watches your repo, opens PRs, "
            "and runs tests via tools."
        ),
        team_name="Shipfast Labs",
        urls=["https://agentdesk.example"],
        video_url="https://youtube.com/watch?v=demo1",
        repo_url="https://github.com/example/agentdesk",
        selected_tracks=["Best MCP / Tool-Using Agent"],
        sponsor_mentions=["Anthropic"],
        extracted_topics=["mcp", "agents", "developer tools", "prs"],
        polish_signals={"video": True, "repo": True, "live_demo": True},
    ),
    PublicSubmission(
        id="sub-agents-2",
        hackathon_id="devpost-ai-agents-2026",
        title="Calendar Copilot",
        tagline="Schedules meetings by chatting with your calendar tools",
        description="LLM agent with calendar and email tool use for busy founders.",
        team_name="SlotFinders",
        video_url="https://youtube.com/watch?v=demo2",
        selected_tracks=["General"],
        extracted_topics=["agents", "calendar", "productivity", "tools"],
        polish_signals={"video": True, "repo": False, "live_demo": True},
    ),
    PublicSubmission(
        id="sub-agents-3",
        hackathon_id="devpost-ai-agents-2026",
        title="HackRadar Lite",
        tagline="Scrapes hackathons and ranks them for your repo",
        description=(
            "Discovers hackathons and scores project fit. Similar idea to event "
            "intelligence agents."
        ),
        team_name="OppFind",
        repo_url="https://github.com/example/hackradar-lite",
        selected_tracks=["Developer Productivity"],
        extracted_topics=["hackathons", "ranking", "agents", "scraping"],
        polish_signals={"video": False, "repo": True, "live_demo": False},
    ),
    PublicSubmission(
        id="sub-agents-4",
        hackathon_id="devpost-ai-agents-2026",
        title="SupportSentry",
        tagline="Customer support agent with RAG over docs",
        description="Classic RAG support bot with ticket triage.",
        team_name="TicketCrush",
        selected_tracks=["General"],
        extracted_topics=["rag", "support", "llm", "chatbot"],
        polish_signals={"video": True, "repo": True, "live_demo": True},
    ),
    PublicSubmission(
        id="sub-climate-1",
        hackathon_id="devpost-climate-tech-2026",
        title="GridSense",
        tagline="IoT + ML for home energy optimization",
        description="Predicts peak load and shifts appliance usage.",
        selected_tracks=["Clean Energy"],
        extracted_topics=["energy", "iot", "optimization", "ml"],
        polish_signals={"video": True, "repo": True, "live_demo": False},
    ),
    PublicSubmission(
        id="sub-climate-2",
        hackathon_id="devpost-climate-tech-2026",
        title="CarbonLedger",
        tagline="Automatic Scope-3 estimation for startups",
        description="Uses invoices and AI to estimate emissions.",
        selected_tracks=["Carbon Intelligence"],
        extracted_topics=["carbon", "emissions", "ai", "finance"],
        polish_signals={"video": False, "repo": True, "live_demo": True},
    ),
]


def ensure_seed_data(repo: Repository) -> dict[str, int]:
    """Upsert synthetic fixtures used only by local demos and tests.

    These records deliberately retain their useful sample content, but are tagged so
    discovery/ranking cannot represent them as live hackathons.
    """
    before_ids = {h.id for h in repo.list_hackathons()}
    for h in SEED_HACKATHONS:
        repo.upsert_hackathon(
            h.model_copy(
                update={
                    "source_kind": "demo",
                    "verification_status": "demo",
                    "verified_at": None,
                    "verification": {
                        "status": "demo",
                        "note": "Synthetic fixture; never a live opportunity.",
                    },
                }
            )
        )
    added_h = len({h.id for h in SEED_HACKATHONS} - before_ids)

    added_s = 0
    for sub in SEED_SUBMISSIONS:
        text = f"{sub.title} {sub.tagline} {sub.description} {' '.join(sub.extracted_topics)}"
        sub.embedding = embed_text(text)
        now = datetime.now(timezone.utc)
        sub.first_seen_at = sub.first_seen_at or now
        sub.last_seen_at = now
        sub.metadata = {**sub.metadata, "source_kind": "demo"}
        before = repo.list_submissions(sub.hackathon_id)
        ids = {s.id for s in before}
        repo.upsert_submission(sub)
        if sub.id not in ids:
            added_s += 1

    return {
        "hackathons_total": len(repo.list_hackathons()),
        "hackathons_added": added_h,
        "submissions_added": added_s,
    }
