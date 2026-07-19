# Tool reference

All tools are registered on the FastMCP server in `app/tools/`. Names below match the MCP tool names.

## Scout agents

| Tool | Summary |
|------|---------|
| `list_scout_agents` | Catalog of agents, modes, required args, engine status |
| `run_scout_agent` | Run an agent; returns `run_id`, events, citations, report |
| `get_scout_run` | Fetch a prior run by `run_id` |

`run_scout_agent` parameters:

- `agent_id` — `opportunity_scout` \| `fit_strategist` \| `gallery_intel` \| `winner_coach` \| `submission_advisor`
- `mode` — `quick` \| `deep` \| `oracle`
- `goal`, `query` — free text
- `project_id`, `hackathon_id` — when required by the agent
- `top_k`, `enrich` — ranking / optional Apodex enrichment

## Discovery

| Tool | Summary |
|------|---------|
| `search_hackathons` | Filter verified, fresh event records by query, date range, mode, geography, stack, prize floor |
| `discover_hackathon_urls` | TinyFish Search candidates independently verified before being returned; selected URLs still need ingestion |
| `verify_hackathon_url` | Visit a public event URL and return page evidence before it can be trusted |
| `get_hackathon_details` | Normalized metadata for one hackathon id |
| `list_tracks` | Tracks and sponsor challenges |
| `extract_rules_and_requirements` | Rules, eligibility, judging, artifacts (`refresh_from_web` optional) |
| `ingest_hackathon_url` | Verify URL first, then Firecrawl ingest + store (needs `FIRECRAWL_API_KEY`) |

## Project

| Tool | Summary |
|------|---------|
| `analyze_project` | From `repo_url` / `demo_url` / `pitch_text` / `readme_text` → `project_id` |
| `derive_project_profile` | Re-derive features for an existing profile |

## Fit & strategy

| Tool | Summary |
|------|---------|
| `score_project_fit` | Dimension breakdown + explanation for one pair |
| `rank_best_targets` | Ranked hackathons for a project |
| `suggest_track_strategy` | Best track + positioning narrative |

Fit formula (also in `hackscout://scoring-framework`):

```text
0.24*theme + 0.18*stack + 0.18*feasibility
+ 0.16*sponsor_fit + 0.14*novelty
+ 0.10*competitive_pressure_adjustment
```

## Winner playbook

| Tool | Summary |
|------|---------|
| `find_past_editions` | Same series and/or similar ended events |
| `list_winning_submissions` | Awards, placement, win signals, links |
| `build_winner_playbook` | Map patterns onto the current project |

## Competitor intelligence (public only)

| Tool | Summary |
|------|---------|
| `discover_public_gallery` | Whether a verified event has a known public gallery |
| `extract_public_submissions` | Public cards from TinyFish; a failed live extraction never falls back silently to cached data |
| `cluster_competitor_projects` | Cluster by idea / track family |
| `find_similar_submissions` | Nearest neighbors to the user project |
| `score_competitor_crowding` | Crowding / novelty risk |
| `suggest_differentiation_moves` | Concrete positioning moves |

## Monitoring

| Tool | Summary |
|------|---------|
| `watch_hackathon` | Watchlist + initial gallery snapshot |
| `refresh_gallery_state` | Refresh stored snapshot |
| `diff_competitor_landscape` | Diff vs last watch snapshot |
| `alert_submission_opportunity_changes` | Go/no-go style alerts for a watched project target |

## Design notes for contributors

- Tools should stay thin: validate → call service/repo → return JSON-serializable dicts with `ok` where useful.
- Never represent demo fixtures, cached records, or a URL-shaped guess as a live hackathon.
- Default discovery/ranking returns only records verified within the configured freshness window. Use `include_demo=true` only for local walkthroughs.
- Live extractors must degrade gracefully when API keys are absent.
