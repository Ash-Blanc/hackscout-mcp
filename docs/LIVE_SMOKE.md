# HackScout LOCAL LIVE_SMOKE

- **When (UTC):** 2026-07-20T11:34:45.384469+00:00
- **Mode:** local in-process tool calls (same code path as MCP stdio)
- **DB:** `data/hackscout_live.db`
- **Firecrawl:** ON
- **TinyFish:** ON
- **Agno:** `openai_compatible` / `accounts/fireworks/models/glm-5p2` (openrouter=yes)

> `include_demo=False` everywhere. Demo seed rows may exist in DB but must not appear in live search.

## 0. Live API probes

- **PASS** `tinyfish_search` — n=3 err=None

```json
{
  "results": [
    {
      "position": 1,
      "site_name": "Devpost",
      "snippet": "OpenAI Build Week is a chance to explore what's possible with GPT-5.6 and Codex. Experiment with new ideas, connect with other builders, and submit a project\u00a0...Read more",
      "title": "OpenAI Build Week: Join a global week of building ... - Devpost",
      "url": "https://openai.devpost.com/"
    },
    {
      "position": 2,
      "site_name": "OpenAI",
      "snippet": "OpenAI Build Week encourages developers, creators, founders, and students from around the world to experiment with new ideas and bring them to life with Codex.",
      "title": "OpenAI Build Week",
      "url": "https://openai.com/build-week/"
    },
    {
      "position": 3,
      "site_name": "Devpost",
      "snippet": "OpenAI Build Week Deadline: Jul 21, 2026 @ 5:00pm PDT. Public $100,000 in cash 43819 participants",
      "title": "OpenAI Build Week",
      "url": "https://devpost.com/submit-to/30223-openai-build-week/manage/submissions"
    }
  ]
}
```

- **PASS** `firecrawl_scrape` — md_len=12158 title=OpenAI Build Week: Join a global week of building with Codex - Devpost
- **PASS** `firecrawl_extract_hackathon` — title='OpenAI Build Week: Join a global week of building with Codex' err=None

```json
{
  "title": "OpenAI Build Week: Join a global week of building with Codex",
  "themes": [
    "Machine Learning",
    "AI",
    "DevOps",
    "Productivity",
    "Education",
    "Developer Tools"
  ],
  "prizes": [
    "$100,000",
    "$100,000 in prizes",
    "$15,000 in cash",
    "$15,000 USD",
    "$650",
    "$10,000 in cash",
    "$10,000 USD"
  ],
  "eligibility": [],
  "judging_criteria": [],
  "submission_deadline": "Jul 21, 2026",
  "start_at": null,
  "end_at": null,
  "status": "ongoing",
  "tracks": [
    {
      "name": "Apps for Your Life",
      "sponsor": null,
      "prize": null,
      "requirements": []
    },
    {
      "name": "Work and productivity",
      "sponsor": null,
      "prize": null,
      "requirements": []
    },
    {
      "name": "Work & Productivity",
      "sponsor": null,
      "prize": null,
      "requirements": []
    },
    {
      "name": "Developer tools",
      "sponsor": null,
      "prize": null,
      "requirements": []
    },
    {
      "name": "Education",
      "sponsor": null,
      "prize": null,
      "requirements": []
    }
  ],
  "public_gallery_url": "https://openai.devpost.com/project-gallery",
  "rules_summary": "1. **Read the [Official Rules](https://openai.devpost.com/rules)**. Review the challenge requirements, eligibility, and submission guidelines. 2. **Install the Devpost Hackathons Plugin.** Access the challenge details, rules, and submission flow directly from the ChatGPT desktop or mobile app. 3. **Get set up with OpenAI.** [Sign up for an OpenAI account](https://auth.openai.com/create-account) then request your free Codex credits on the Resources tab by Friday, July 17th at 12:00 PM PT. 4. **Explore the docs.** Learn about [GPT-5.6](https://developers.openai.com/api/docs/guides/latest-model?model=gpt-5.6) and Codex with the available [quickstart](https://learn.chatgpt.com/docs/quickstart) before you begin. 5. **Pick your track and build.**Find the track that best fits your idea, then subm",
  "source": "firecrawl_scrape_parse"
}
```


Registered tool names (28): ['alert_submission_opportunity_changes', 'analyze_project', 'build_winner_playbook', 'cluster_competitor_projects', 'derive_project_profile', 'diff_competitor_landscape', 'discover_hackathon_urls', 'discover_public_gallery', 'extract_public_submissions', 'extract_rules_and_requirements', 'find_past_editions', 'find_similar_submissions', 'get_hackathon_details', 'get_scout_run', 'ingest_hackathon_url', 'list_scout_agents', 'list_tracks', 'list_winning_submissions', 'rank_best_targets', 'refresh_gallery_state', 'run_scout_agent', 'score_competitor_crowding', 'score_project_fit', 'search_hackathons', 'suggest_differentiation_moves', 'suggest_track_strategy', 'verify_hackathon_url', 'watch_hackathon']


## 1. verify_hackathon_url

- **PASS** `verify_hackathon_url` — status=200

```json
{
  "ok": true,
  "verification": {
    "ok": true,
    "url": "https://openai.devpost.com/",
    "final_url": "https://openai.devpost.com/",
    "checked_at": "2026-07-20T11:34:49.709448+00:00",
    "method": "direct_http",
    "http_status": 200,
    "content_type": "text/html; charset=utf-8",
    "title": "OpenAI Build Week: Join a global week of building with Codex - Devpost",
    "hackathon_signals": [
      "hackathon",
      "project gallery"
    ],
    "error": null
  }
}
```


## 2. ingest_hackathon_url (live Firecrawl → store)

- **PASS** `ingest_hackathon_url` — hackathon_id=web-5a4f44b819 err=None

```json
{
  "ok": true,
  "error": null,
  "hackathon_id": "web-5a4f44b819",
  "title": "OpenAI Build Week: Join a global week of building with Codex",
  "status": "ongoing",
  "source_kind": "ingested",
  "tracks": [
    {
      "id": "web-5a4f44b819-0",
      "hackathon_id": "web-5a4f44b819",
      "name": "Apps for Your Life",
      "sponsor": null,
      "requirements": [],
      "prize": null,
      "keywords": []
    },
    {
      "id": "web-5a4f44b819-1",
      "hackathon_id": "web-5a4f44b819",
      "name": "Work and productivity",
      "sponsor": null,
      "requirements": [],
      "prize": null,
      "keywords": []
    },
    {
      "id": "web-5a4f44b819-2",
      "hackathon_id": "web-5a4f44b819",
      "name": "Work & Productivity",
      "sponsor": null,
      "requirements": [],
      "prize": null,
      "keywords": []
    },
    {
      "id": "web-5a4f44b819-3",
      "hackathon_id": "web-5a4f44b819",
      "name": "Developer tools",
      "sponsor": null,
      "requirements": [],
      "prize": null,
      "keywords": []
    },
    {
      "id": "web-5a4f44b819-4",
      "hackathon_id": "web-5a4f44b819",
      "name": "Education",
      "sponsor": null,
      "requirements": [],
      "prize": null,
      "keywords": []
    }
  ]
}
```

  title=OpenAI Build Week: Join a global week of building with Codex status=ongoing

## 2b. discover_hackathon_urls + ingest a TinyFish candidate

- **PASS** `discover_hackathon_urls` — n=0

```json
{
  "ok": true,
  "query": "AI agents hackathon 2026 Devpost",
  "source": "tinyfish_search",
  "search_endpoint": "https://api.search.tinyfish.ai",
  "discovered_count": 5,
  "verified_count": 5,
  "verified_candidates": [
    {
      "url": "https://airia-hackathon.devpost.com/",
      "title": "Airia AI Agents Hackathon: Build AI agents that meet ... - Devpost",
      "snippet": "Feb 16 \u2013 Mar 19, 2026 Online Public $7,000 in cash 1488 participants. Join us for an exciting virtual hackathon where you'll create cutting-edge AI agents that ...",
      "verification": {
        "ok": true,
        "url": "https://airia-hackathon.devpost.com/",
        "final_url": "https://airia-hackathon.devpost.com/",
        "checked_at": "2026-07-20T11:34:55.959188+00:00",
        "method": "direct_http",
        "http_status": 200,
        "content_type": "text/html; charset=utf-8",
        "title": "Airia AI Agents Hackathon: Build AI agents that meet users in their daily platforms, or orchestrate autonomous multi-agent workflows across your tech stack\u2014intelligence everywhere it&#39;s needed. - Devpost",
        "hackathon_signals": [
          "hackathon",
          "project gallery"
        ],
        "error": null
      }
    },
    {
      "url": "https://rapid-agent.devpost.com/",
      "title": "Google Cloud Rapid Agent Hackathon: Building ... - Devpost",
      "snippet": "Your mission is to engineer a functional agent that solves a real-world challenge\u2014specifically targeting your work, personal life, hobbies, or daily routines.",
      "verification": {
        "ok": true,
        "url": "https://rapid-agent.devpost.com/",
        "final_url": "https://rapid-agent.devpost.com/",
        "checked_at": "2026-07-20T11:34:55.964163+00:00",
        "method": "direct_http",
        "http_status": 200,
        "content_type": "text/html; charset=utf-8",
        "title": "Google Cloud Rapid Agent Hackathon: Building Agents for Real-World Challenges - Devpost",
        "hackathon_signals": [
          "hackathon",
          "project gallery"
        ],
        "error": null
      }
    },
    {
      "url": "https://deep-agents-hackathon.devpost.com/",
      "title": "Deep Agents Hackathon: We've stacked real infra and real AI ...",
      "snippet": "We've stacked real infra and real AI so your hack ships as a product, not a slide. This hackathon has ended. Hacking starts at 11:00AM PT on Mar 27 and ends at ...",
      "verification": {
        "ok": true
... (truncated)
```

- **FAIL** `ingest_second_event` — no secondary candidate ingested (ok if only one live)

## 3. search_hackathons (include_demo=False)

- **PASS** `search_hackathons_live_only` — n=2 demo_leaks=0

```json
{
  "sample": [
    {
      "id": "web-5a4f44b819",
      "title": "OpenAI Build Week: Join a global week of building with Codex",
      "status": "ongoing",
      "url": "https://openai.devpost.com/",
      "mode": "online",
      "location": null,
      "themes": [
        "Machine Learning",
        "AI",
        "DevOps",
        "Productivity",
        "Education",
        "Developer Tools"
      ],
      "prize_total_usd": null,
      "submission_deadline": null,
      "track_count": 5,
      "has_public_gallery": true,
      "stack_match": 0.0,
      "host_platform": "web",
      "trust": {
        "source_kind": "ingested",
        "verification_status": "verified",
        "verified_at": "2026-07-20T11:34:51.487240+00:00",
        "is_live_discoverable": true
      }
    },
    {
      "id": "web-984ae755fe",
      "title": "Build with DataHub",
      "status": "ongoing",
      "url": "https://datahub.devpost.com/",
      "mode": "online",
      "location": null,
      "themes": [
        "Machine Learning",
        "AI",
        "DevOps"
      ],
      "prize_total_usd": null,
      "submission_deadline": null,
      "track_count": 0,
      "has_public_gallery": true,
      "stack_match": 0.0,
      "host_platform": "web",
      "trust": {
        "source_kind": "ingested",
        "verification_status": "verified",
        "verified_at": "2026-07-20T10:19:52.370083+00:00",
        "is_live_discoverable": true
      }
    }
  ],
  "trust_policy": {
    "live_only": true,
    "verification_max_age_hours": 72
  },
  "filters": {
    "query": "",
    "date_range": "upcoming_and_ongoing",
    "mode": "any",
    "geography": "any",
    "stack": "",
    "prize_min": 0,
    "include_demo": false
  }
}
```


## 4. analyze_project (this repo)

- **PASS** `analyze_project` — project_id=proj-d4f8c43e90cf

```json
{
  "id": "proj-d4f8c43e90cf",
  "repo_url": "https://github.com/Ash-Blanc/hackscout-mcp",
  "demo_url": null,
  "title": "hackscout-mcp",
  "summary": "HackScout MCP helps builders pick hackathons, tracks, and differentiation using fit scores, winner playbooks, and public gallery intel. Python + FastMCP.",
  "problem_space": "hackathon discovery and competitive positioning",
  "target_users": [
    "hackathon builders"
  ],
  "tech_stack": [
    "agents",
    "anthropic",
    "fastmcp",
    "openai",
    "python",
    "sqlite"
  ],
  "model_usage": [
    "claude",
    "gpt-4",
    "gpt-5"
  ],
  "novelty_tags": [
    "agent",
    "competitor",
    "differentiation",
    "fit score",
    "gallery",
    "hackathon",
    "mcp",
    "novelty"
  ],
  "maturity_level": "prototype",
  "demo_readiness": 0.55,
  "artifacts_available": [
    "github repo",
    "write-up"
  ],
  "pitch_text": "HackScout MCP helps builders pick hackathons, tracks, and differentiation using fit scores, winner playbooks, and public gallery intel. Python + FastMCP.",
  "readme_text": "# HackScout MCP\n\n**A Developer Tools MCP server for builders and agent runtimes that already have something worth submitting.**\n\nHackScout is a [FastMCP](https://gofastmcp.com) server for developer workflows: agents and builders use it to pick where to submit, which track to target, and how to differentiate \u2014 using fit scoring, past-winner patterns, and **public** gallery intel.\n\nThe builder-facing Vite website is maintained and deployed separately in\n[Ash-Blanc/hackscout-web](https://github.com/Ash-Blanc/hackscout-web).\n\nIt is not another hackathon listing feed. Given a live project, it answers:\n\n1. Where should I submit?\n2. Which track / sponsor challenge fits?\n3. How crowded is the idea space, and what should I change?\n\n## Features\n\n- Discover verified, fresh ongoing / upcoming hackathons (synthetic fixtures require explicit opt-in)\n- Profile a project from repo, demo, pitch, or README\n- Explainable project\u2192hackathon fit scores\n- Winner playbooks from past editions and similar events\n- Public gallery crowding, nearest neighbors, differentiation moves\n- Specialized **scout agents** (Agno + Nia-inspired roles) for multi-step plans\n\nAPI keys are optional. Without them, the synthetic fixtures remain available for explicit local demos, but are never returned as live opportunities.\n\n## Requirements\n\n- Python 3.12+\n- [uv](https://docs.astral.sh/uv/) (recommended)\n\n## In
... (truncated)
```


## 5. rank_best_targets + score + track strategy

- **PASS** `rank_best_targets` — count=2 top=OpenAI Build Week: Join a global week of building with Codex

```json
{
  "targets": [
    {
      "project_id": "proj-d4f8c43e90cf",
      "hackathon_id": "web-5a4f44b819",
      "track_id": "web-5a4f44b819-3",
      "overall_score": 0.5682,
      "theme_match_score": 0.468,
      "stack_match_score": 0.5725,
      "feasibility_score": 0.7325,
      "novelty_score": 0.5,
      "sponsor_fit_score": 0.5372,
      "competitive_pressure_score": 0.35,
      "explanation": "Fit for 'OpenAI Build Week: Join a global week of building with Codex' is 57%. Strongest dimension: feasibility. Best track: Developer tools.",
      "reasons": [
        "Tech stack aligns with rewarded or sponsor-favored tools.",
        "Project maturity supports a credible demo before the deadline.",
        "Recommended track: Developer tools."
      ],
      "risks": [],
      "missing_requirements": [],
      "pitch_reframing": "hackscout-mcp should lead with the problem for Machine Learning, AI, DevOps, then show the working demo and stack choices that judges at OpenAI Build Week: Join a global week of building with Codex reward. Frame it for the 'Developer tools' track. Close with a clear novelty claim versus crowded 'AI wrapper' submissions.",
      "confidence": 0.6,
      "metadata": {
        "best_track": {
          "id": "web-5a4f44b819-3",
          "hackathon_id": "web-5a4f44b819",
          "name": "Developer tools",
          "sponsor": null,
          "requirements": [],
          "prize": null,
          "keywords": []
        },
        "nearest_competitors": [],
        "weights": {
          "theme": 0.24,
          "stack": 0.18,
          "feasibility": 0.18,
          "sponsor": 0.16,
          "novelty": 0.14,
          "competitive": 0.1
        }
      },
      "hackathon_title": "OpenAI Build Week: Join a global week of building with Codex",
      "hackathon_url": "https://openai.devpost.com/",
      "hackathon_trust": {
        "source_kind": "ingested",
        "verification_status": "verified",
        "verified_at": "2026-07-20T11:34:51.487240+00:00"
      }
    },
    {
      "project_id": "proj-d4f8c43e90cf",
      "hackathon_id": "web-984ae755fe",
      "track_id": null,
      "overall_score": 0.5234,
      "theme_match_score": 0.3175,
      "stack_match_score": 0.5781,
      "feasibility_score": 0.7325,
      "novelty_score": 0.5,
      "sponsor_fit_score": 0.477,
      "competitive_pressure_score": 0.35,
      "explanation": "Fit for 'Build with DataHub' is 52%. Strongest dimension: feasibility. Best track: general.",
 
... (truncated)
```

- **PASS** `score_project_fit` — hackathon=web-5a4f44b819

```json
{
  "project_id": "proj-d4f8c43e90cf",
  "hackathon_id": "web-5a4f44b819",
  "track_id": "web-5a4f44b819-3",
  "overall_score": 0.5682,
  "theme_match_score": 0.468,
  "stack_match_score": 0.5725,
  "feasibility_score": 0.7325,
  "novelty_score": 0.5,
  "sponsor_fit_score": 0.5372,
  "competitive_pressure_score": 0.35,
  "explanation": "Fit for 'OpenAI Build Week: Join a global week of building with Codex' is 57%. Strongest dimension: feasibility. Best track: Developer tools.",
  "reasons": [
    "Tech stack aligns with rewarded or sponsor-favored tools.",
    "Project maturity supports a credible demo before the deadline.",
    "Recommended track: Developer tools."
  ],
  "risks": [],
  "missing_requirements": [],
  "pitch_reframing": "hackscout-mcp should lead with the problem for Machine Learning, AI, DevOps, then show the working demo and stack choices that judges at OpenAI Build Week: Join a global week of building with Codex reward. Frame it for the 'Developer tools' track. Close with a clear novelty claim versus crowded 'AI wrapper' submissions.",
  "confidence": 0.6,
  "metadata": {
    "best_track": {
      "id": "web-5a4f44b819-3",
      "hackathon_id": "web-5a4f44b819",
      "name": "Developer tools",
      "sponsor": null,
      "requirements": [],
      "prize": null,
      "keywords": []
    },
    "nearest_competitors": [],
    "weights": {
      "theme": 0.24,
      "stack": 0.18,
      "feasibility": 0.18,
      "sponsor": 0.16,
      "novelty": 0.14,
      "competitive": 0.1
    }
  }
}
```

- **PASS** `suggest_track_strategy` — ok

```json
{
  "ok": true,
  "project_id": "proj-d4f8c43e90cf",
  "hackathon_id": "web-5a4f44b819",
  "hackathon_trust": {
    "source_kind": "ingested",
    "verification_status": "verified",
    "verified_at": "2026-07-20T11:34:51.487240+00:00"
  },
  "recommended_track": {
    "id": "web-5a4f44b819-3",
    "hackathon_id": "web-5a4f44b819",
    "name": "Developer tools",
    "sponsor": null,
    "requirements": [],
    "prize": null,
    "keywords": []
  },
  "go_no_go": "go",
  "overall_score": 0.5682,
  "pitch_reframing": "hackscout-mcp should lead with the problem for Machine Learning, AI, DevOps, then show the working demo and stack choices that judges at OpenAI Build Week: Join a global week of building with Codex reward. Frame it for the 'Developer tools' track. Close with a clear novelty claim versus crowded 'AI wrapper' submissions.",
  "why": [
    "Tech stack aligns with rewarded or sponsor-favored tools.",
    "Project maturity supports a credible demo before the deadline.",
    "Recommended track: Developer tools."
  ],
  "risks": [],
  "missing_requirements": [],
  "tactics": [
    "Lead the submission with problem framing aligned to: Machine Learning, AI, DevOps.",
    "Show a polished demo early \u2014 judges overweight working artifacts.",
    "Call out sponsor-aligned tech explicitly in the write-up if choosing a sponsored track.",
    "Differentiate from crowded clusters using suggest_differentiation_moves."
  ]
}
```

- **PASS** `get_hackathon_details` — web-5a4f44b819

```json
{
  "id": "web-5a4f44b819",
  "title": "OpenAI Build Week: Join a global week of building with Codex",
  "host_platform": "web",
  "url": "https://openai.devpost.com/",
  "status": "ongoing",
  "online_offline": "online",
  "location": null,
  "start_at": null,
  "end_at": null,
  "submission_deadline": null,
  "eligibility": [],
  "themes": [
    "Machine Learning",
    "AI",
    "DevOps",
    "Productivity",
    "Education",
    "Developer Tools"
  ],
  "prizes": [
    "$100,000",
    "$100,000 in prizes",
    "$15,000 in cash",
    "$15,000 USD",
    "$650",
    "$10,000 in cash",
    "$10,000 USD"
  ],
  "rules_text": "1. **Read the [Official Rules](https://openai.devpost.com/rules)**. Review the challenge requirements, eligibility, and submission guidelines. 2. **Install the Devpost Hackathons Plugin.** Access the challenge details, rules, and submission flow directly from the ChatGPT desktop or mobile app. 3. **Get set up with OpenAI.** [Sign up for an OpenAI account](https://auth.openai.com/create-account) then request your free Codex credits on the Resources tab by Friday, July 17th at 12:00 PM PT. 4. **Explore the docs.** Learn about [GPT-5.6](https://developers.openai.com/api/docs/guides/latest-model?model=gpt-5.6) and Codex with the available [quickstart](https://learn.chatgpt.com/docs/quickstart) before you begin. 5. **Pick your track and build.**Find the track that best fits your idea, then subm",
  "judging_criteria": [],
  "tracks": [
    {
      "id": "web-5a4f44b819-0",
      "hackathon_id": "web-5a4f44b819",
      "name": "Apps for Your Life",
      "sponsor": null,
      "requirements": [],
      "prize": null,
      "keywords": []
    },
    {
      "id": "web-5a4f44b819-1",
      "hackathon_id": "web-5a4f44b819",
      "name": "Work and productivity",
      "sponsor": null,
      "requirements": [],
      "prize": null,
      "keywords": []
    },
    {
      "id": "web-5a4f44b819-2",
      "hackathon_id": "web-5a4f44b819",
      "name": "Work & Productivity",
      "sponsor": null,
      "requirements": [],
      "prize": null,
      "keywords": []
    },
    {
      "id": "web-5a4f44b819-3",
      "hackathon_id": "web-5a4f44b819",
      "name": "Developer tools",
      "sponsor": null,
      "requirements": [],
      "prize": null,
      "keywords": []
    },
    {
      "id": "web-5a4f44b819-4",
      "hackathon_id": "web-5a4f44b819",
      "name": "Education",
      "sponsor": null,
      "requirements": [],
      "prize": null,
  
... (truncated)
```

- **PASS** `list_tracks` — n=5

```json
{
  "ok": true,
  "hackathon_id": "web-5a4f44b819",
  "title": "OpenAI Build Week: Join a global week of building with Codex",
  "tracks": [
    {
      "id": "web-5a4f44b819-0",
      "hackathon_id": "web-5a4f44b819",
      "name": "Apps for Your Life",
      "sponsor": null,
      "requirements": [],
      "prize": null,
      "keywords": []
    },
    {
      "id": "web-5a4f44b819-1",
      "hackathon_id": "web-5a4f44b819",
      "name": "Work and productivity",
      "sponsor": null,
      "requirements": [],
      "prize": null,
      "keywords": []
    },
    {
      "id": "web-5a4f44b819-2",
      "hackathon_id": "web-5a4f44b819",
      "name": "Work & Productivity",
      "sponsor": null,
      "requirements": [],
      "prize": null,
      "keywords": []
    },
    {
      "id": "web-5a4f44b819-3",
      "hackathon_id": "web-5a4f44b819",
      "name": "Developer tools",
      "sponsor": null,
      "requirements": [],
      "prize": null,
      "keywords": []
    },
    {
      "id": "web-5a4f44b819-4",
      "hackathon_id": "web-5a4f44b819",
      "name": "Education",
      "sponsor": null,
      "requirements": [],
      "prize": null,
      "keywords": []
    }
  ]
}
```

- **PASS** `extract_rules_and_requirements` — refresh_from_web=True

```json
{
  "ok": true,
  "hackathon_id": "web-5a4f44b819",
  "title": "OpenAI Build Week: Join a global week of building with Codex",
  "rules_text": "1. **Read the [Official Rules](https://openai.devpost.com/rules)**. Review the challenge requirements, eligibility, and submission guidelines. 2. **Install the Devpost Hackathons Plugin.** Access the challenge details, rules, and submission flow directly from the ChatGPT desktop or mobile app. 3. **Get set up with OpenAI.** [Sign up for an OpenAI account](https://auth.openai.com/create-account) then request your free Codex credits on the Resources tab by Friday, July 17th at 12:00 PM PT. 4. **Explore the docs.** Learn about [GPT-5.6](https://developers.openai.com/api/docs/guides/latest-model?model=gpt-5.6) and Codex with the available [quickstart](https://learn.chatgpt.com/docs/quickstart) before you begin. 5. **Pick your track and build.**Find the track that best fits your idea, then subm",
  "eligibility": [],
  "judging_criteria": [],
  "artifact_requirements": [],
  "tracks": [
    {
      "id": "web-5a4f44b819-0",
      "hackathon_id": "web-5a4f44b819",
      "name": "Apps for Your Life",
      "sponsor": null,
      "requirements": [],
      "prize": null,
      "keywords": []
    },
    {
      "id": "web-5a4f44b819-1",
      "hackathon_id": "web-5a4f44b819",
      "name": "Work and productivity",
      "sponsor": null,
      "requirements": [],
      "prize": null,
      "keywords": []
    },
    {
      "id": "web-5a4f44b819-2",
      "hackathon_id": "web-5a4f44b819",
      "name": "Work & Productivity",
      "sponsor": null,
      "requirements": [],
      "prize": null,
      "keywords": []
    },
    {
      "id": "web-5a4f44b819-3",
      "hackathon_id": "web-5a4f44b819",
      "name": "Developer tools",
      "sponsor": null,
      "requirements": [],
      "prize": null,
      "keywords": []
    },
    {
      "id": "web-5a4f44b819-4",
      "hackathon_id": "web-5a4f44b819",
      "name": "Education",
      "sponsor": null,
      "requirements": [],
      "prize": null,
      "keywords": []
    }
  ],
  "web_enrichment": {
    "ok": true,
    "url": "https://openai.devpost.com/",
    "extracted": {
      "title": "OpenAI Build Week: Join a global week of building with Codex",
      "themes": [
        "Machine Learning",
        "AI",
        "DevOps",
        "Productivity",
        "Education",
        "Developer Tools"
      ],
      "prizes": [
        "$100,000",
        "$100,000 in prizes",
 
... (truncated)
```


## 6. winner playbook

- **PASS** `find_past_editions` — keys=['ok', 'hackathon_id', 'title', 'series_id', 'count', 'related']

```json
{
  "ok": true,
  "hackathon_id": "web-5a4f44b819",
  "title": "OpenAI Build Week: Join a global week of building with Codex",
  "series_id": null,
  "count": 2,
  "related": [
    {
      "hackathon_id": "web-fd43174442",
      "title": "New & upcoming hackathons \u00b7 Devpost",
      "relation": "similar",
      "similarity": 0.6429,
      "series_id": null,
      "edition_year": null,
      "url": "https://devpost.com/hackathons",
      "themes": [
        "Machine Learning",
        "AI",
        "DevOps",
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

- **PASS** `list_winning_submissions` — ok=True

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

- **PASS** `build_winner_playbook` — ok

```json
{
  "ok": true,
  "partial": true,
  "message": "No past winners indexed for related events yet. Try find_past_editions, or ingest a past gallery when APIs are configured.",
  "project_id": "proj-d4f8c43e90cf",
  "target_hackathon_id": "web-5a4f44b819",
  "target_title": "OpenAI Build Week: Join a global week of building with Codex",
  "reference_events": [],
  "winner_patterns": {
    "winner_count": 0,
    "common_topics": [],
    "common_tracks": [],
    "polish_rates": {},
    "recurring_win_signals": [],
    "sponsor_mentions": []
  },
  "project_vs_winners": {
    "aligned_winner_topics": [],
    "gap_topics_vs_winners": [],
    "polish_gaps_vs_winners": [],
    "nearest_past_winners": []
  },
  "winning_strategy": {
    "executive_summary": "No past winners indexed yet for this target \u2014 seed or extract winners, then re-run.",
    "positioning": "hackscout-mcp should enter OpenAI Build Week: Join a global week of building with Codex framed as a judge-proof workflow product: clear user, live demo in under 90s, and explicit proof against stated criteria.",
    "must_ship_before_submit": [],
    "heavy_inspo_from": [],
    "playbook_steps": [
      "Study 2\u20133 nearest past winners: note demo length, proof metrics, and track framing.",
      "Rewrite your pitch headline to lead with outcome, not model name.",
      "Match winner polish bar: video + repo + live demo if those rates were high historically.",
      "Pick the track with historical winner density that still fits your stack.",
      "Add one 'proof artifact' winners shared (benchmark, before/after, or eval table).",
      "Differentiate: keep winner *format*, change the niche so you don't look like a remake."
    ],
    "judge_checklist": [
      "Hit criterion: Impact",
      "Hit criterion: Demo quality"
    ],
    "confidence": 0.35
  },
  "guardrail": "Inspiration from publicly announced winners / public galleries only. Do not copy code or brand assets; adapt patterns to your own product."
}
```


## 7. gallery / competitor intel (live TinyFish when possible)

- **PASS** `discover_public_gallery` — None

```json
{
  "ok": true,
  "hackathon_id": "web-5a4f44b819",
  "title": "OpenAI Build Week: Join a global week of building with Codex",
  "has_public_gallery": true,
  "public_gallery_url": "https://openai.devpost.com/project-gallery",
  "verification_status": "verified",
  "source_kind": "ingested",
  "note": "Gallery available for public landscape analysis."
}
```

- **PASS** `extract_public_submissions` — ok=True n=0 err=None

```json
{
  "ok": true,
  "hackathon_id": "web-5a4f44b819",
  "gallery_url": "https://openai.devpost.com/project-gallery",
  "source": "live_empty",
  "count": 0,
  "submissions": [],
  "message": "The public gallery was checked live and currently exposes no project cards.",
  "live_extraction": {
    "ok": true,
    "url": "https://openai.devpost.com/project-gallery",
    "submissions": [],
    "raw": {
      "run_id": "ac843e21-b942-44b8-99f4-1cdf60d2f817",
      "status": "COMPLETED",
      "started_at": "2026-07-20T11:35:03.320Z",
      "finished_at": "2026-07-20T11:35:29.995Z",
      "num_of_steps": 7,
      "result": {
        "submissions": []
      },
      "error": null
    },
    "endpoint": "https://agent.tinyfish.ai/v1/automation/run",
    "run_id": "ac843e21-b942-44b8-99f4-1cdf60d2f817"
  },
  "firecrawl": {
    "ok": true,
    "markdown_len": 525
  },
  "guardrail": "Cached submissions are intentionally omitted from a live empty-gallery result."
}
```

- **PASS** `suggest_differentiation_moves` — ok

```json
{
  "ok": true,
  "project_id": "proj-d4f8c43e90cf",
  "hackathon_id": "web-5a4f44b819",
  "crowded_clusters": [],
  "nearest_competitors": [],
  "differentiation_moves": [
    "Lead with a sharper niche user + workflow, not a generic 'AI agent' headline.",
    "Ship a crisp 90-second demo video and live URL \u2014 polish beats idea novelty in crowded fields.",
    "Name the white-space: state what you deliberately do NOT do versus lookalike projects.",
    "Consider under-filled tracks: Apps for Your Life, Work and productivity, Work & Productivity.",
    "Double down on MCP/tool-protocol depth \u2014 many agent demos are shallow wrappers."
  ],
  "submission_angle": "Position hackscout-mcp as the hackathon discovery and competitive positioning intelligence layer with measurable judge outcomes, not another generic chatbot.",
  "guardrail": "Based only on publicly visible gallery data."
}
```


## 8. scout agents (local)

- **PASS** `list_scout_agents` — count=5 agno={'primary': 'agno', 'agno_enabled': True, 'model_provider': 'openai_compatible', 'model_id': 'accounts/fireworks/models/glm-5p2', 'azure_openai_configured': False, 'azure_foundry_configured': False, 'openrouter_configured': True, 'openai_compatible_configured': True, 'openai_configured': True, 'fallback': 'deterministic (no LLM credentials)', 'providers': [{'id': 'azure_openai', 'label': 'Azure OpenAI / Foundry GPT deployment', 'env': 'AZURE_OPENAI_API_KEY, AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_DEPLOYMENT'}, {'id': 'azure_foundry', 'label': 'Azure AI Foundry inference API', 'env': 'AZURE_API_KEY, AZURE_ENDPOINT'}, {'id': 'openrouter', 'label': 'OpenRouter', 'env': 'OPENROUTER_API_KEY (+ AGNO_MODEL_ID like openai/gpt-4.1-nano)'}, {'id': 'openai_compatible', 'label': 'Any OpenAI-compatible API (Together, Groq, Ollama, vLLM, LiteLLM, …)', 'env': 'OPENAI_COMPATIBLE_BASE_URL, OPENAI_COMPATIBLE_API_KEY (or OPENAI_API_KEY)'}, {'id': 'openai', 'label': 'OpenAI platform', 'env': 'OPENAI_API_KEY'}, {'id': 'anthropic', 'label': 'Anthropic Claude', 'env': 'ANTHROPIC_API_KEY'}, {'id': 'google', 'label': 'Google Gemini', 'env': 'GOOGLE_API_KEY'}, {'id': 'azure_foundry_claude', 'label': 'Claude via Azure AI Foundry', 'env': 'Azure Foundry Claude resource / ANTHROPIC_FOUNDRY_RESOURCE'}], 'latency_model_picks': {'gpt-4.1-nano': {'tier': 'default', 'why': 'Best latency + cheap + solid tool calling for scout agents', 'family': 'gpt-4.1'}, 'gpt-4.1-mini': {'tier': 'smart-fast', 'why': 'Slightly smarter than nano, still latency-focused', 'family': 'gpt-4.1'}, 'gpt-5.4-nano': {'tier': 'newest-nano', 'why': 'Newest nano; use minimal reasoning — can still be slower than 4.1-nano', 'family': 'gpt-5.4'}, 'gpt-5-nano': {'tier': 'cheap-reasoning', 'why': 'Very cheap input; reasoning may hurt interactive latency', 'family': 'gpt-5'}}}

```json
{
  "primary": "agno",
  "agno_enabled": true,
  "model_provider": "openai_compatible",
  "model_id": "accounts/fireworks/models/glm-5p2",
  "azure_openai_configured": false,
  "azure_foundry_configured": false,
  "openrouter_configured": true,
  "openai_compatible_configured": true,
  "openai_configured": true,
  "fallback": "deterministic (no LLM credentials)",
  "providers": [
    {
      "id": "azure_openai",
      "label": "Azure OpenAI / Foundry GPT deployment",
      "env": "AZURE_OPENAI_API_KEY, AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_DEPLOYMENT"
    },
    {
      "id": "azure_foundry",
      "label": "Azure AI Foundry inference API",
      "env": "AZURE_API_KEY, AZURE_ENDPOINT"
    },
    {
      "id": "openrouter",
      "label": "OpenRouter",
      "env": "OPENROUTER_API_KEY (+ AGNO_MODEL_ID like openai/gpt-4.1-nano)"
    },
    {
      "id": "openai_compatible",
      "label": "Any OpenAI-compatible API (Together, Groq, Ollama, vLLM, LiteLLM, \u2026)",
      "env": "OPENAI_COMPATIBLE_BASE_URL, OPENAI_COMPATIBLE_API_KEY (or OPENAI_API_KEY)"
    },
    {
      "id": "openai",
      "label": "OpenAI platform",
      "env": "OPENAI_API_KEY"
    },
    {
      "id": "anthropic",
      "label": "Anthropic Claude",
      "env": "ANTHROPIC_API_KEY"
    },
    {
      "id": "google",
      "label": "Google Gemini",
      "env": "GOOGLE_API_KEY"
    },
    {
      "id": "azure_foundry_claude",
      "label": "Claude via Azure AI Foundry",
      "env": "Azure Foundry Claude resource / ANTHROPIC_FOUNDRY_RESOURCE"
    }
  ],
  "latency_model_picks": {
    "gpt-4.1-nano": {
      "tier": "default",
      "why": "Best latency + cheap + solid tool calling for scout agents",
      "family": "gpt-4.1"
    },
    "gpt-4.1-mini": {
      "tier": "smart-fast",
      "why": "Slightly smarter than nano, still latency-focused",
      "family": "gpt-4.1"
    },
    "gpt-5.4-nano": {
      "tier": "newest-nano",
      "why": "Newest nano; use minimal reasoning \u2014 can still be slower than 4.1-nano",
      "family": "gpt-5.4"
    },
    "gpt-5-nano": {
      "tier": "cheap-reasoning",
      "why": "Very cheap input; reasoning may hurt interactive latency",
      "family": "gpt-5"
    }
  }
}
```

- **PASS** `run_scout_agent_opportunity_scout_quick` — run_id=run-0bab031a5f9d status=None

```json
{
  "ok": true,
  "engine": "deterministic_fallback",
  "run_id": "run-0bab031a5f9d",
  "agent": {
    "id": "opportunity_scout",
    "name": "Opportunity Scout",
    "mode": "quick",
    "capabilities": [
      "search_hackathons",
      "get_hackathon_details",
      "list_tracks"
    ],
    "framework": "deterministic"
  },
  "goal": "Find open/upcoming hackathons fit for an MCP hackathon-intel product",
  "project_id": "proj-d4f8c43e90cf",
  "hackathon_id": null,
  "started_at": "2026-07-20T11:36:12.167747+00:00",
  "finished_at": "2026-07-20T11:36:12.168282+00:00",
  "duration_ms": 0,
  "events": [
    {
      "phase": "INIT",
      "tool": "spawn_agent",
      "status": "ok",
      "detail": {
        "agent": "Opportunity Scout",
        "mode": "quick",
        "engine": "deterministic",
        "note": "Set OPENAI_API_KEY (or provider key) to use Agno LLM agents"
      }
    },
    {
      "phase": "DISCOVER",
      "tool": "load_project",
      "status": "ok",
      "detail": {
        "project_id": "proj-d4f8c43e90cf"
      }
    },
    {
      "phase": "DISCOVER",
      "tool": "search_hackathons",
      "status": "ok",
      "detail": {
        "query": "AI MCP developer tools hackathons",
        "stack": "agents,anthropic,fastmcp,openai,python,sqlite",
        "mode": "quick"
      }
    }
  ],
  "citations": [
    {
      "kind": "project",
      "ref_id": "proj-d4f8c43e90cf",
      "title": "hackscout-mcp",
      "note": "stack/theme bias"
    },
    {
      "kind": "hackathon",
      "ref_id": "web-5a4f44b819",
      "title": "OpenAI Build Week: Join a global week of building with Codex",
      "note": ""
    }
  ],
  "report": {
    "executive_summary": "Found 1 verified, fresh candidate hackathons for query 'AI MCP developer tools hackathons'; returning top 1 (quick mode).",
    "query": "AI MCP developer tools hackathons",
    "candidates": [
      {
        "id": "web-5a4f44b819",
        "title": "OpenAI Build Week: Join a global week of building with Codex",
        "status": "ongoing",
        "url": "https://openai.devpost.com/",
        "themes": [
          "Machine Learning",
          "AI",
          "DevOps",
          "Productivity",
          "Education",
          "Developer Tools"
        ],
        "prize_total_usd": null,
        "score": 1.2,
        "has_public_gallery": true,
        "trust": {
          "source_kind": "ingested",
          "verification_status": "verified",
          "verified_at": "2026-07-20T11:34
... (truncated)
```

- **PASS** `run_scout_agent_submission_advisor_quick` — run_id=run-62c28824d70e status=None

```json
{
  "ok": true,
  "engine": "deterministic_fallback",
  "run_id": "run-62c28824d70e",
  "agent": {
    "id": "submission_advisor",
    "name": "Submission Advisor",
    "mode": "quick",
    "capabilities": [
      "rank_best_targets",
      "suggest_track_strategy",
      "build_winner_playbook",
      "suggest_differentiation_moves",
      "score_competitor_crowding"
    ],
    "framework": "deterministic"
  },
  "goal": "Plan submission strategy for OpenAI Build Week / best fit events",
  "project_id": "proj-d4f8c43e90cf",
  "hackathon_id": "web-5a4f44b819",
  "started_at": "2026-07-20T11:36:52.222314+00:00",
  "finished_at": "2026-07-20T11:36:52.224313+00:00",
  "duration_ms": 1,
  "events": [
    {
      "phase": "INIT",
      "tool": "spawn_agent",
      "status": "ok",
      "detail": {
        "agent": "Submission Advisor",
        "mode": "quick",
        "engine": "deterministic",
        "note": "Set OPENAI_API_KEY (or provider key) to use Agno LLM agents"
      }
    },
    {
      "phase": "DISCOVER",
      "tool": "use_provided_hackathon",
      "status": "ok",
      "detail": {
        "hackathon_id": "web-5a4f44b819"
      }
    },
    {
      "phase": "FIT",
      "tool": "fit_strategist.subagent",
      "status": "ok",
      "detail": {
        "hackathon_id": "web-5a4f44b819"
      }
    },
    {
      "phase": "DISCOVER",
      "tool": "extract_rules_and_requirements",
      "status": "ok",
      "detail": {
        "hackathon_id": "web-5a4f44b819"
      }
    },
    {
      "phase": "SEARCH",
      "tool": "score_project_fit",
      "status": "ok",
      "detail": {
        "mode": "quick"
      }
    },
    {
      "phase": "WINNERS",
      "tool": "winner_coach.subagent",
      "status": "skipped",
      "detail": {
        "skipped": true
      }
    },
    {
      "phase": "GALLERY",
      "tool": "gallery_intel.subagent",
      "status": "skipped",
      "detail": {
        "skipped": true,
        "reason": "quick mode or no public gallery"
      }
    },
    {
      "phase": "SYNTHESIZE",
      "tool": "compose_submission_plan",
      "status": "ok",
      "detail": {
        "mode": "quick"
      }
    }
  ],
  "citations": [
    {
      "kind": "project",
      "ref_id": "proj-d4f8c43e90cf",
      "title": "hackscout-mcp",
      "note": ""
    },
    {
      "kind": "hackathon",
      "ref_id": "web-5a4f44b819",
      "title": "OpenAI Build Week: Join a global week of building with Codex",
      "note": "selected target"
    },
... (truncated)
```


## 9. trust boundary inventory

- **PASS** `db_inventory` — live=6 demo_seed=8

```json
{
  "live": [
    {
      "id": "web-5a4f44b819",
      "title": "OpenAI Build Week: Join a global week of building with Codex",
      "source": "ingested",
      "status": "ongoing"
    },
    {
      "id": "web-984ae755fe",
      "title": "Build with DataHub",
      "source": "ingested",
      "status": "ongoing"
    },
    {
      "id": "web-ed2092064a",
      "title": "Google Cloud Rapid Agent Hackathon: Building Agents for Real-World Challenges",
      "source": "ingested",
      "status": "ended"
    },
    {
      "id": "web-fd43174442",
      "title": "New & upcoming hackathons \u00b7 Devpost",
      "source": "ingested",
      "status": "ended"
    },
    {
      "id": "web-9ec872447b",
      "title": "Deep Agents Hackathon",
      "source": "ingested",
      "status": "ended"
    },
    {
      "id": "web-faf4c0aa1d",
      "title": "Airia AI Agents Hackathon",
      "source": "ingested",
      "status": "ended"
    }
  ],
  "demo_sample": [
    "AI Agents Global Hackathon",
    "AI Agents Global Hackathon 2025",
    "LLM Tools Summit Hackathon",
    "MLH Web3 Summer Sprint",
    "Climate Tech Build Challenge"
  ]
}
```


## Summary

- Passed: **24**
- Failed: **1**
- Critical failures: none

### Core local path
1. Live scrape/extract → ingest real event
2. analyze_project on real repo
3. rank_best_targets with include_demo=False returning that event
4. Optional: gallery + scout agent
