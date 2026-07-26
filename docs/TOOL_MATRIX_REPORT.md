# HackScout TOOL MATRIX REPORT

- **When (UTC):** 2026-07-20T13:20:30.589497+00:00
- **DB:** `./data/hackscout_live.db`
- **Root:** `/home/ash/lab/hackscout-mcp`


## 1. In-process FastMCP Client

- **PASS** `inproc/list_tools` — n=28

```json
{
  "tools": [
    "alert_submission_opportunity_changes",
    "analyze_project",
    "build_winner_playbook",
    "cluster_competitor_projects",
    "derive_project_profile",
    "diff_competitor_landscape",
    "discover_hackathon_urls",
    "discover_public_gallery",
    "extract_public_submissions",
    "extract_rules_and_requirements",
    "find_past_editions",
    "find_similar_submissions",
    "get_hackathon_details",
    "get_scout_run",
    "ingest_hackathon_url",
    "list_scout_agents",
    "list_tracks",
    "list_winning_submissions",
    "rank_best_targets",
    "refresh_gallery_state",
    "run_scout_agent",
    "score_competitor_crowding",
    "score_project_fit",
    "search_hackathons",
    "suggest_differentiation_moves",
    "suggest_track_strategy",
    "verify_hackathon_url",
    "watch_hackathon"
  ]
}
```


## inproc: tool chain (28 tools)

- **PASS** `inproc/discover_hackathon_urls` — source=tinyfish_search verified=5

```json
{
  "verified_count": 5,
  "sample": [
    {
      "url": "https://airia-hackathon.devpost.com/",
      "title": "Airia AI Agents Hackathon: Build AI agents that meet users in ... - Devpost",
      "snippet": "Feb 16 \u2013 Mar 19, 2026 Online Public $7,000 in cash 1488 participants. Join us for an exciting virtual hackathon where you'll create cutting-edge AI agents that ...",
      "verification": {
        "ok": true,
        "url": "https://airia-hackathon.devpost.com/",
        "final_url": "https://airia-hackathon.devpost.com/",
        "checked_at": "2026-07-20T13:20:33.687971+00:00",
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
      "title": "Google Cloud Rapid Agent Hackathon: Building Agents for Real ... - Devpost",
      "snippet": "Your mission is to engineer a functional agent that solves a real-world challenge\u2014specifically targeting your work, personal life, hobbies, or daily routines.",
      "verification": {
        "ok": true,
        "url": "https://rapid-agent.devpost.com/",
        "final_url": "https://rapid-agent.devpost.com/",
        "checked_at": "2026-07-20T13:20:33
... (truncated)
```

- **PASS** `inproc/verify_hackathon_url` — status=200
- **PASS** `inproc/ingest_hackathon_url` — id=web-5a4f44b819 title=None
- **PASS** `inproc/search_hackathons` — count=1 demo_leaks_check=live_only
- **PASS** `inproc/get_hackathon_details` — id=web-5a4f44b819
- **PASS** `inproc/list_tracks` — n=5
- **PASS** `inproc/extract_rules_and_requirements` — keys=['ok', 'hackathon_id', 'title', 'rules_text', 'eligibility', 'judging_criteria', 'artifact_requirements', 'tracks']
- **PASS** `inproc/analyze_project` — project_id=proj-bcd8822e7baa keys=['ok', 'project_id', 'profile']
- **PASS** `inproc/derive_project_profile` — id=proj-bcd8822e7baa
- **PASS** `inproc/rank_best_targets` — n=3 top=OpenAI Build Week: Join a global week of building with Codex
- **PASS** `inproc/score_project_fit` — score=0.637 track=web-5a4f44b819-3
- **PASS** `inproc/suggest_track_strategy` — track=Developer tools go=go
- **PASS** `inproc/find_past_editions` — count=2
- **PASS** `inproc/list_winning_submissions` — count=0
- **PASS** `inproc/build_winner_playbook` — partial=True
- **PASS** `inproc/discover_public_gallery` — url=https://openai.devpost.com/project-gallery
- **PASS** `inproc/extract_public_submissions` — n=0 source=live_empty healthy_empty=True
- **PASS** `inproc/cluster_competitor_projects` — ok=False clusters=None subs=None err=No public submissions stored. Run extract_public_submissions first.
- **PASS** `inproc/find_similar_submissions` — ok=False err=No public submissions stored. Run extract_public_submissions first.
- **PASS** `inproc/score_competitor_crowding` — crowding=0.15
- **PASS** `inproc/suggest_differentiation_moves` — moves=5
- **PASS** `inproc/watch_hackathon` — msg=Watching OpenAI Build Week: Join a global week of building with Codex. Use refre
- **PASS** `inproc/refresh_gallery_state` — keys=['ok', 'watch', 'added', 'removed', 'submission_count']
- **PASS** `inproc/diff_competitor_landscape` — keys=['ok', 'hackathon_id', 'since_timestamp', 'baseline_at', 'current_at', 'added', 'removed', 'unchanged_count']
- **PASS** `inproc/alert_submission_opportunity_changes` — alerts=1
- **PASS** `inproc/list_scout_agents` — count=5
- **PASS** `inproc/run_scout_agent` — run_id=run-1275b251c20e summary_len=141 err=None
- **PASS** `inproc/get_scout_run` — keys=['ok', 'engine', 'run_id', 'agent', 'goal', 'project_id', 'hackathon_id', 'started_at', 'finished_at', 'duration_ms']

## inproc: resources + prompts

- **PASS** `inproc/list_resources` — n=4

```json
{
  "uris": [
    "hackscout://version",
    "hackscout://scoring-framework",
    "hackscout://scout-agents",
    "hackscout://hackathons"
  ]
}
```

- **PASS** `inproc/read_resource:hackscout://version` — bytes=385
- **PASS** `inproc/read_resource:hackscout://scoring-framework` — bytes=522
- **PASS** `inproc/read_resource:hackscout://scout-agents` — bytes=1352
- **PASS** `inproc/read_resource:hackscout://hackathons` — bytes=1069
- **PASS** `inproc/list_prompts` — n=6

```json
{
  "names": [
    "choose_best_track",
    "summarize_novelty_risks",
    "generate_uncrowded_submission_angle",
    "rewrite_pitch_for_sponsor",
    "craft_winner_playbook",
    "run_oracle_submission_plan"
  ]
}
```

- **PASS** `inproc/get_prompt:choose_best_track` — len=697
- **PASS** `inproc/get_prompt:summarize_novelty_risks` — len=800
- **PASS** `inproc/get_prompt:generate_uncrowded_submission_angle` — len=778
- **PASS** `inproc/get_prompt:rewrite_pitch_for_sponsor` — len=829
- **PASS** `inproc/get_prompt:craft_winner_playbook` — len=998
- **PASS** `inproc/get_prompt:run_oracle_submission_plan` — len=424

## 2. Stdio subprocess (`uv run hackscout-mcp`)

- **PASS** `stdio/list_tools` — n=28

## stdio: tool chain (28 tools)

- **PASS** `stdio/discover_hackathon_urls` — source=tinyfish_search verified=5

```json
{
  "verified_count": 5,
  "sample": [
    {
      "url": "https://airia-hackathon.devpost.com/",
      "title": "Airia AI Agents Hackathon: Build AI agents that meet users in ... - Devpost",
      "snippet": "Feb 16 \u2013 Mar 19, 2026 Online Public $7,000 in cash 1488 participants. Join us for an exciting virtual hackathon where you'll create cutting-edge AI agents that ...",
      "verification": {
        "ok": true,
        "url": "https://airia-hackathon.devpost.com/",
        "final_url": "https://airia-hackathon.devpost.com/",
        "checked_at": "2026-07-20T13:21:27.338427+00:00",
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
      "title": "Google Cloud Rapid Agent Hackathon: Building Agents for Real ... - Devpost",
      "snippet": "Your mission is to engineer a functional agent that solves a real-world challenge\u2014specifically targeting your work, personal life, hobbies, or daily routines.",
      "verification": {
        "ok": true,
        "url": "https://rapid-agent.devpost.com/",
        "final_url": "https://rapid-agent.devpost.com/",
        "checked_at": "2026-07-20T13:21:27
... (truncated)
```

- **PASS** `stdio/verify_hackathon_url` — status=200
- **PASS** `stdio/ingest_hackathon_url` — id=web-5a4f44b819 title=None
- **PASS** `stdio/search_hackathons` — count=1 demo_leaks_check=live_only
- **PASS** `stdio/get_hackathon_details` — id=web-5a4f44b819
- **PASS** `stdio/list_tracks` — n=5
- **PASS** `stdio/extract_rules_and_requirements` — keys=['ok', 'hackathon_id', 'title', 'rules_text', 'eligibility', 'judging_criteria', 'artifact_requirements', 'tracks']
- **PASS** `stdio/analyze_project` — project_id=proj-bcd8822e7baa keys=['ok', 'project_id', 'profile']
- **PASS** `stdio/derive_project_profile` — id=proj-bcd8822e7baa
- **PASS** `stdio/rank_best_targets` — n=3 top=OpenAI Build Week: Join a global week of building with Codex
- **PASS** `stdio/score_project_fit` — score=0.637 track=web-5a4f44b819-3
- **PASS** `stdio/suggest_track_strategy` — track=Developer tools go=go
- **PASS** `stdio/find_past_editions` — count=2
- **PASS** `stdio/list_winning_submissions` — count=0
- **PASS** `stdio/build_winner_playbook` — partial=True
- **PASS** `stdio/discover_public_gallery` — url=https://openai.devpost.com/project-gallery
- **PASS** `stdio/extract_public_submissions` — n=0 source=live_empty healthy_empty=True
- **PASS** `stdio/cluster_competitor_projects` — ok=False clusters=None subs=None err=No public submissions stored. Run extract_public_submissions first.
- **PASS** `stdio/find_similar_submissions` — ok=False err=No public submissions stored. Run extract_public_submissions first.
- **PASS** `stdio/score_competitor_crowding` — crowding=0.15
- **PASS** `stdio/suggest_differentiation_moves` — moves=5
- **PASS** `stdio/watch_hackathon` — msg=Watching OpenAI Build Week: Join a global week of building with Codex. Use refre
- **PASS** `stdio/refresh_gallery_state` — keys=['ok', 'watch', 'added', 'removed', 'submission_count']
- **PASS** `stdio/diff_competitor_landscape` — keys=['ok', 'hackathon_id', 'since_timestamp', 'baseline_at', 'current_at', 'added', 'removed', 'unchanged_count']
- **PASS** `stdio/alert_submission_opportunity_changes` — alerts=1
- **PASS** `stdio/list_scout_agents` — count=5
- **PASS** `stdio/run_scout_agent` — run_id=run-bbea83b1e2cc summary_len=141 err=None
- **PASS** `stdio/get_scout_run` — keys=['ok', 'engine', 'run_id', 'agent', 'goal', 'project_id', 'hackathon_id', 'started_at', 'finished_at', 'duration_ms']

## stdio: resources + prompts

- **PASS** `stdio/list_resources` — n=4

```json
{
  "uris": [
    "hackscout://version",
    "hackscout://scoring-framework",
    "hackscout://scout-agents",
    "hackscout://hackathons"
  ]
}
```

- **PASS** `stdio/read_resource:hackscout://version` — bytes=385
- **PASS** `stdio/read_resource:hackscout://scoring-framework` — bytes=522
- **PASS** `stdio/read_resource:hackscout://scout-agents` — bytes=1352
- **PASS** `stdio/read_resource:hackscout://hackathons` — bytes=1069
- **PASS** `stdio/list_prompts` — n=6

```json
{
  "names": [
    "choose_best_track",
    "summarize_novelty_risks",
    "generate_uncrowded_submission_angle",
    "rewrite_pitch_for_sponsor",
    "craft_winner_playbook",
    "run_oracle_submission_plan"
  ]
}
```

- **PASS** `stdio/get_prompt:choose_best_track` — len=697
- **PASS** `stdio/get_prompt:summarize_novelty_risks` — len=800
- **PASS** `stdio/get_prompt:generate_uncrowded_submission_angle` — len=778
- **PASS** `stdio/get_prompt:rewrite_pitch_for_sponsor` — len=829
- **PASS** `stdio/get_prompt:craft_winner_playbook` — len=998
- **PASS** `stdio/get_prompt:run_oracle_submission_plan` — len=424

## Summary

- **Passed:** 82
- **Failed:** 0
- **Duration:** 79s
- **Failures:** none
- **inproc tool checks:** 37/37 pass
- **stdio tool checks:** 37/37 pass
