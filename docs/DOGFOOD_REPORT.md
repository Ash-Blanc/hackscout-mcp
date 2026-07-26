# HackScout DOGFOOD REPORT

- **When (UTC):** 2026-07-20T11:37:23.552014+00:00
- **DB:** `data/hackscout_live.db`
- **Firecrawl:** True
- **TinyFish:** True
- **Agno:** `openai_compatible` / `accounts/fireworks/models/glm-5p2` (compat=True)

Registered tools: 28

## 1. Discover + ingest live events

- **PASS** `discover_hackathon_urls` — verified=7 discovered=7

```json
{
  "sample": [
    {
      "url": "https://agentic-ai-innovation-2026.devpost.com/",
      "title": "Agentic AI Innovation Challenge 2026: Build autonomous AI agents ...",
      "snippet": "This hackathon invites students, developers, designers, and innovators worldwide to build autonomous AI agents that can reason, plan, make decisions, and take ...",
      "verification": {
        "ok": true,
        "url": "https://agentic-ai-innovation-2026.devpost.com/",
        "final_url": "https://agentic-ai-innovation-2026.devpost.com/",
        "checked_at": "2026-07-20T11:37:25.710252+00:00",
        "method": "direct_http",
        "http_status": 200,
        "content_type": "text/html; charset=utf-8",
        "title": "Agentic AI Innovation Challenge 2026: Build autonomous AI agents that reason, plan, and act to solve real-world challenges across healthcare, education, business, sustainability, and more - Devpost",
        "hackathon_signals": [
          "hackathon",
          "project gallery",
          "submission deadline"
        ],
        "error": null
      }
    },
    {
      "url": "https://devpost.com/c/artificial-intelligence",
      "title": "The home for AI hackathons",
      "snippet": "Global AI Hackathon Series with Qwen Cloud. Build your own AI Agent on Qwen Cloud - compete for $70K in prizes across five tracks. $45,000 in prizes.",
      "verification": {
        "ok": true,
        "url": "https://devpost.com/c/artificial-intelligence",
        "final_url": "https://devpost.com/c/artificial-intelligence",
        "checked_at": "2026-07-20T11:37:25.715844+00:00",
        "method": "direct_http",
        "http_status": 200,
        "content_type": "text/html; charset=utf-8",
        "title": "Find and organize AI hackathons | Devpost - The home for hackathons",
        "hackathon_signals": [
          "hackathon",
          "hack day",
          "build challenge",
          "buildathon",
          "submission deadline"
        ],
        "error": null
      }
    },
    {
      "url": "https://airia-hackathon.devpost.com/",
      "title": "Airia AI Agents Hackathon: Build AI agents that meet users in ... - Devpost",
      "snippet": "Public $7,
... (truncated)
```

- **PASS** `ingest:openai.devpost.com/` — id=web-5a4f44b819 title=OpenAI Build Week: Join a global week of building with Codex err=None
- **PASS** `ingest:airia-hackathon.devpost.com/` — id=web-faf4c0aa1d title=Airia AI Agents Hackathon err=None
- **PASS** `ingest:deep-agents-hackathon.devpost.com/` — id=web-9ec872447b title=Deep Agents Hackathon err=None
- **PASS** `ingest:agentic-ai-innovation-2026.devpost.com/` — id=web-2a4c9e9bd2 title=Agentic AI Innovation Challenge 2026 err=None
- **PASS** `ingest:devpost.com/hackathons` — id=web-fd43174442 title=New & upcoming hackathons · Devpost err=None
- **PASS** `search_live_only` — n=3 demo_leaks=0

```json
{
  "titles": [
    "New & upcoming hackathons \u00b7 Devpost",
    "OpenAI Build Week: Join a global week of building with Codex",
    "Build with DataHub"
  ]
}
```


## 2. Dogfood local projects

- **PASS** `analyze:hackscout-mcp` — id=proj-fc3286929e99 stack=['agents', 'anthropic', 'fastmcp', 'openai', 'python', 'sqlite'] maturity=prototype
- **PASS** `rank:hackscout-mcp` — top=OpenAI Build Week: Join a global week of building with Codex score=0.5682 n=3

```json
{
  "targets": [
    {
      "title": "OpenAI Build Week: Join a global week of building with Codex",
      "score": 0.5682,
      "track": "web-5a4f44b819-3"
    },
    {
      "title": "Build with DataHub",
      "score": 0.5234,
      "track": null
    },
    {
      "title": "New & upcoming hackathons \u00b7 Devpost",
      "score": 0.3684,
      "track": "web-fd43174442-0"
    }
  ]
}
```

- **PASS** `track:hackscout-mcp` — {'id': 'web-5a4f44b819-3', 'hackathon_id': 'web-5a4f44b819', 'name': 'Developer tools', 'sponsor': None, 'requirements': [], 'prize': None, 'keywords': []}
- **PASS** `analyze:paperpilot` — id=proj-83309d24bc28 stack=['agents', 'postgres', 'python', 'react', 'typescript'] maturity=mvp
- **PASS** `rank:paperpilot` — top=OpenAI Build Week: Join a global week of building with Codex score=0.5691 n=3

```json
{
  "targets": [
    {
      "title": "OpenAI Build Week: Join a global week of building with Codex",
      "score": 0.5691,
      "track": "web-5a4f44b819-3"
    },
    {
      "title": "Build with DataHub",
      "score": 0.5235,
      "track": null
    },
    {
      "title": "New & upcoming hackathons \u00b7 Devpost",
      "score": 0.3688,
      "track": "web-fd43174442-0"
    }
  ]
}
```

- **PASS** `track:paperpilot` — {'id': 'web-5a4f44b819-3', 'hackathon_id': 'web-5a4f44b819', 'name': 'Developer tools', 'sponsor': None, 'requirements': [], 'prize': None, 'keywords': []}
- **PASS** `analyze:frontier-agent` — id=proj-49109c99b5f1 stack=['agents', 'docker', 'fastmcp', 'openai', 'postgres', 'python', 'rag', 'sqlite'] maturity=mvp
- **PASS** `rank:frontier-agent` — top=OpenAI Build Week: Join a global week of building with Codex score=0.6215 n=3

```json
{
  "targets": [
    {
      "title": "OpenAI Build Week: Join a global week of building with Codex",
      "score": 0.6215,
      "track": "web-5a4f44b819-3"
    },
    {
      "title": "Build with DataHub",
      "score": 0.5777,
      "track": null
    },
    {
      "title": "New & upcoming hackathons \u00b7 Devpost",
      "score": 0.4087,
      "track": "web-fd43174442-0"
    }
  ]
}
```

- **PASS** `track:frontier-agent` — {'id': 'web-5a4f44b819-3', 'hackathon_id': 'web-5a4f44b819', 'name': 'Developer tools', 'sponsor': None, 'requirements': [], 'prize': None, 'keywords': []}

## 3. Gallery extraction (prefer event with public projects)

- **PASS** `gallery_discover:web-5a4f44b819` — url=https://openai.devpost.com/project-gallery
- **PASS** `gallery_extract:web-5a4f44b819` — n=0 source=live_empty healthy_empty=True err=None

```json
{
  "sample": []
}
```

- **PASS** `gallery_discover:web-faf4c0aa1d` — url=https://airia-hackathon.devpost.com/project-gallery
- **PASS** `gallery_extract:web-faf4c0aa1d` — n=0 source=live_empty healthy_empty=True err=None

```json
{
  "sample": []
}
```

- **PASS** `gallery_discover:web-9ec872447b` — url=https://deep-agents-hackathon.devpost.com/project-gallery
- **PASS** `gallery_extract:web-9ec872447b` — n=0 source=live_empty healthy_empty=True err=None

```json
{
  "sample": []
}
```

- **PASS** `gallery_discover:web-2a4c9e9bd2` — url=https://agentic-ai-innovation-2026.devpost.com/project-gallery
- **PASS** `gallery_extract:web-2a4c9e9bd2` — n=61 source=tinyfish healthy_empty=False err=None

```json
{
  "sample": [
    {
      "id": "ti-0d24005f63",
      "title": "Yoru",
      "tagline": "Your resume becomes a roadmap and an agent that walks it with you",
      "tracks": [],
      "topics": [],
      "repo_url": "",
      "video_url": "",
      "polish_signals": {
        "video": false,
        "repo": false,
        "live_demo": false
      }
    },
    {
      "id": "ti-09cac70725",
      "title": "RASIP --- Resilient Autonomous Swarm Intelligence Platform",
      "tagline": "RASIP is an intelligent autonomous drone swarm platform built for civilian disaster response, search & rescue, environmental monitoring, infrastructure inspection, and smart city operations",
      "tracks": [],
      "topics": [],
      "repo_url": "",
      "video_url": "",
      "polish_signals": {
        "video": false,
        "repo": false,
        "live_demo": false
      }
    },
    {
      "id": "ti-eb7c59c871",
      "title": "RiverSense AI",
      "tagline": "RiverSense AI: Decoding genomic trails for real-time aquatic conservation and early pollution warnings",
      "tracks": [],
      "topics": [],
      "repo_url": "",
      "video_url": "",
      "polish_signals": {
        "video": false,
        "repo": false,
        "live_demo": false
      }
    }
  ]
}
```

- **PASS** `differentiation_with_competitors` — moves=6

```json
{
  "ok": true,
  "project_id": "proj-fc3286929e99",
  "hackathon_id": "web-2a4c9e9bd2",
  "crowded_clusters": [
    "EduGenie AI Assistant Development",
    "EduGenine AI student Assistant",
    "Yoru"
  ],
  "nearest_competitors": [
    {
      "title": "AI PharmaX",
      "similarity": 0.2774,
      "tagline": "AI-powered platform for drug repurposing using multi-source biomedical data and intelligent agent workflows.",
      "tracks": []
    },
    {
      "title": "MineralIQ",
      "similarity": 0.2584,
      "tagline": "AI-powered mineral exploration that analyzes geological data to identify promising mineral deposits faster, smarter, and more accurately.",
      "tracks": []
    },
    {
      "title": "Forze IDE",
      "similarity": 0.2525,
      "tagline": "Forze IDE: The Sovereign OS for Startup Founders. A desktop workbench fusing code editing, parallel AI agent grids, local secret blocking, and build-in-public marketing tools.",
      "tracks": []
    }
  ],
  "differentiation_moves": [
    "Lead with a sharper niche user + workflow, not a generic 'AI agent' headline.",
    "Ship a crisp 90-second demo video and live URL \u2014 polish beats idea novelty in crowded fields.",
    "Name the white-space: state what you deliberately do NOT do versus lookalike projects.",
    "Avoid blending into crowded clusters around: EduGenie AI Assistant Development, EduGenine AI student Assistant, Yoru.",
    "Consider under-filled tracks: Education.",
    "Double down on MCP/tool-protocol depth \u2014 many agent demos are shallow wrappers."
  ],
  "submission_angle": "Position hackscout-mcp as the hackathon discovery and competitive positioning intelligence layer with measurable judge outcomes, not another generic chatbot.",
  "guardrail": "Based only on publicly visible gallery data."
}
```

- **PASS** `cluster_competitors` — ['ok', 'hackathon_id', 'submission_count', 'cluster_count', 'clusters', 'track_saturation']

```json
{
  "ok": true,
  "hackathon_id": "web-2a4c9e9bd2",
  "submission_count": 61,
  "cluster_count": 59,
  "clusters": [
    {
      "cluster_id": "cluster-44",
      "size": 2,
      "label": "EduGenie AI Assistant Development",
      "top_topics": [],
      "top_tracks": [],
      "members": [
        {
          "id": "ti-5e0f791b20",
          "title": "EduGenie AI Assistant Development",
          "tagline": "EduGenie AI helps students learn faster with personalized tutoring, instant answers",
          "tracks": []
        },
        {
          "id": "ti-5398bae775",
          "title": "EduGenie AI Student Assistant",
          "tagline": "Learn Smarter. Achieve More. Power by AI.",
          "tracks": []
        }
      ]
    },
    {
      "cluster_id": "cluster-46",
      "size": 2,
      "label": "EduGenine AI student Assistant",
      "top_topics": [],
      "top_tracks": [],
      "members": [
        {
          "id": "ti-c915e800d4",
          "title": "EduGenine AI student Assistant",
          "tagline": "EduGenine AI Student Assistant is an AI-powered learning companion that delivers personalized tutoring, instant answers, quizzes, and study support to help students learn smarter.",
          "tracks": []
        },
        {
          "id": "ti-12d65718c2",
          "title": "eduGenie AI student Assistant",
          "tagline": "EduGenie AI Student Assistant delivers personalized learning, instant doubt-solving, quizzes, and study plans to help students learn faster, improve grades, and stay motivated.",
          "tracks": []
        }
      ]
    },
    {
      "cluster_id": "cluster-1",
      "size": 1,
      "label": "Yoru",
      "top_topics": [],
      "top_tracks": [],
      "members": [
        {
          "id": "ti-0d24005f63",
          "title": "Yoru",
          "tagline": "Your resume becomes a roadmap and an agent that walks it with you",
          "tracks": []
        }
      ]
    },
    {
      "cluster_id": "cluster-2",
      "size": 1,
      "label": "RASIP --- Resilient Autonomous Swarm Intelligence Platform",
      "top_topics": [],
      "top_tracks": [],
      "members": [
        {
          "id": "ti-09cac70725",
         
... (truncated)
```

- **PASS** `gallery_extraction_health` — at least one live gallery returned cards or an explicit healthy empty result

## 4. Winner playbook + monitoring

- **PASS** `find_past_editions` — ['ok', 'hackathon_id', 'title', 'series_id', 'count', 'related']

```json
{
  "ok": true,
  "hackathon_id": "web-5a4f44b819",
  "title": "OpenAI Build Week: Join a global week of building with Codex",
  "series_id": null,
  "count": 2,
  "related": [
    {
      "hackathon_id": "web-2a4c9e9bd2",
      "title": "Agentic AI Innovation Challenge 2026",
      "relation": "similar",
      "similarity": 0.5625,
      "series_id": null,
      "edition_year": null,
      "url": "https://agentic-ai-innovation-2026.devpost.com/",
      "themes": [
        "Machine Learning",
        "AI",
        "Productivity",
        "Education"
      ],
      "judging_criteria": [],
      "has_public_gallery": true
    },
    {
      "hackathon_id": "web-faf4c0aa1d",
      "title": "Airia AI Agents Hackathon",
      "relation": "similar",
      "similarity": 0.4634,
      "series_id": null,
      "edition_year": null,
      "url": "https://airia-hackathon.devpost.com/",
      "themes": [
        "Machine Learning",
        "AI",
        "Productivity"
      ],
      "judging_criteria": [],
      "has_public_gallery": true
    }
  ]
}
```

- **PASS** `list_winning_submissions` — ['ok', 'hackathon_id', 'title', 'status', 'winners_announced', 'count', 'winners', 'guardrail']

```json
{
  "ok": true,
  "hackathon_id": "web-5a4f44b819",
  "title": "OpenAI Build Week: Join a global week of building with Codex",
  "status": "ongoing",
  "winners_announced": false,
  "count": 0,
  "winners": [],
  "guardrail": "Public winner announcements / public galleries only."
}
```

- **PASS** `build_winner_playbook` — ['ok', 'partial', 'message', 'project_id', 'target_hackathon_id', 'target_title', 'reference_events', 'winner_patterns', 'project_vs_winners', 'winning_strategy']

```json
{
  "partial": true,
  "message": "No past winners indexed for related events yet. Try find_past_editions, or ingest a past gallery when APIs are configured.",
  "strategy": "No past winners indexed yet for this target \u2014 seed or extract winners, then re-run."
}
```

- **PASS** `watch_hackathon` — ['ok', 'watch', 'hackathon_title', 'message']

```json
{
  "ok": true,
  "watch": {
    "hackathon_id": "web-5a4f44b819",
    "created_at": "2026-07-20 10:07:37",
    "last_refreshed_at": "2026-07-20 11:52:29",
    "snapshot": {
      "captured_at": "2026-07-20T11:52:29.027188+00:00",
      "submission_ids": [],
      "submission_count": 0,
      "titles": {},
      "topics": []
    }
  },
  "hackathon_title": "OpenAI Build Week: Join a global week of building with Codex",
  "message": "Watching OpenAI Build Week: Join a global week of building with Codex. Use refresh_gallery_state / diff_competitor_landscape for updates."
}
```


## 5. Scout agents (all 5, quick mode)

- **PASS** `agent:opportunity_scout` — 40977ms findings=0 recs=0 conf=0.7

```json
{
  "executive_summary": "Found 1 verified, fresh candidate hackathons for query 'MCP AI developer tools'; returning top 1 (quick mode).",
  "key_findings": [],
  "recommendations": [],
  "confidence": 0.7,
  "run_id": "run-2586f79424fb"
}
```

- **PASS** `agent:fit_strategist` — 40094ms findings=0 recs=0 conf=0.6

```json
{
  "executive_summary": "Fit for 'OpenAI Build Week: Join a global week of building with Codex' is 57%. Strongest dimension: feasibility. Best track: Developer tools.",
  "key_findings": [],
  "recommendations": [],
  "confidence": 0.6,
  "run_id": "run-93a9754f15de"
}
```

- **PASS** `agent:gallery_intel` — 77563ms findings=0 recs=0 conf=0.45

```json
{
  "executive_summary": "Extracted 0 submissions from OpenAI Build Week: Join a global week of building with Codex public gallery, 0 clusters, crowding=0%.",
  "key_findings": [],
  "recommendations": [],
  "confidence": 0.45,
  "run_id": "run-5bd719ce5be3"
}
```

- **PASS** `agent:winner_coach` — 40068ms findings=0 recs=0 conf=0.35

```json
{
  "executive_summary": "No past winners indexed yet for this target \u2014 seed or extract winners, then re-run.",
  "key_findings": [],
  "recommendations": [],
  "confidence": 0.35,
  "run_id": "run-493fc1c3e75e"
}
```

- **PASS** `agent:submission_advisor` — 40109ms findings=0 recs=0 conf=0.55

```json
{
  "executive_summary": "hackscout-mcp \u2192 OpenAI Build Week: Join a global week of building with Codex: go (57% fit). Combined fit, past-winner patterns, and live gallery signals into one submission plan.",
  "key_findings": [],
  "recommendations": [],
  "confidence": 0.55,
  "run_id": "run-542e9cd06d41"
}
```


## 6. FastMCP Client protocol chain

- **PASS** `mcp_list_tools` — n=28
- **PASS** `mcp_list_prompts` — n=6
- **PASS** `mcp_list_resources` — n=4
- **PASS** `mcp_call_search` — count=3
- **PASS** `mcp_call_analyze` — project_id=proj-51250430164f
- **PASS** `mcp_call_rank` — n=3
- **PASS** `mcp_call_list_agents` — count=5

## 7. Trust boundary

- **PASS** `trust_no_demo_in_live_search` — live_search=3 demo_search=8 leaks=0
- **PASS** `db_state` — live=7 demo_seed=8 projects=3

```json
{
  "live": [
    {
      "id": "web-fd43174442",
      "title": "New & upcoming hackathons \u00b7 Devpost",
      "source": "ingested"
    },
    {
      "id": "web-2a4c9e9bd2",
      "title": "Agentic AI Innovation Challenge 2026",
      "source": "ingested"
    },
    {
      "id": "web-9ec872447b",
      "title": "Deep Agents Hackathon",
      "source": "ingested"
    },
    {
      "id": "web-faf4c0aa1d",
      "title": "Airia AI Agents Hackathon",
      "source": "ingested"
    },
    {
      "id": "web-5a4f44b819",
      "title": "OpenAI Build Week: Join a global week of building with Codex",
      "source": "ingested"
    },
    {
      "id": "web-984ae755fe",
      "title": "Build with DataHub",
      "source": "ingested"
    },
    {
      "id": "web-ed2092064a",
      "title": "Google Cloud Rapid Agent Hackathon: Building Agents for Real-World Challenges",
      "source": "ingested"
    }
  ],
  "projects": {
    "hackscout-mcp": "proj-fc3286929e99",
    "paperpilot": "proj-83309d24bc28",
    "frontier-agent": "proj-49109c99b5f1"
  }
}
```


## Summary

- **Passed:** 45
- **Failed:** 0
- **Failures:** none
- **Duration:** 1147s

### Verdict
- Core path (ingest→analyze→rank→MCP): **GREEN**
- Scout agents OK: **5/5**
- Gallery extraction health: **GREEN**
- Gallery with submissions: **YES**
