# HackScout MCP — usage guide

This guide covers running the server, wiring it into an MCP client, and the two main ways to use it: **scout agents** and **atomic tools**.

## Install

```bash
git clone https://github.com/Ash-Blanc/hackscout-mcp.git
cd hackscout-mcp
cp .env.example .env
uv sync
```

Keys in `.env` are optional. Empty keys → seed hackathons + sample public submissions + deterministic agent fallbacks.

## Start the server

```bash
uv run hackscout-mcp
```

The process speaks MCP over **stdio** (typical for Cursor / Claude Desktop). Leave it running under your client’s process manager — don’t expect a browser UI.

### Verify without a client

```bash
uv run python scripts/demo_flow.py
```

That runs analyze → rank → neighbor peek against local seed data.

## Client configuration

### Cursor

Project or user MCP config:

```json
{
  "mcpServers": {
    "hackscout": {
      "command": "uv",
      "args": [
        "run",
        "--directory",
        "/absolute/path/to/hackscout-mcp",
        "hackscout-mcp"
      ],
      "env": {
        "FIRECRAWL_API_KEY": "",
        "TINYFISH_API_KEY": "",
        "AZURE_OPENAI_API_KEY": "",
        "AZURE_OPENAI_ENDPOINT": "https://YOUR_RESOURCE.openai.azure.com/",
        "AZURE_OPENAI_DEPLOYMENT": "gpt-4.1-nano"
      }
    }
  }
}
```

Use an **absolute** `--directory` path. Relative paths break when the client’s cwd isn’t the repo.

### Claude Desktop

Same `command` / `args` / `env` block under `mcpServers` in the Claude Desktop config file.

### Env vs config `env`

- `.env` in the repo is loaded by the process (`python-dotenv`) when you run from that directory.
- Client `env` overrides are useful when the client doesn’t inherit your shell environment.

## Resources (read-only context)

| URI | Contents |
|-----|----------|
| `hackscout://version` | Version + which integrations are enabled |
| `hackscout://scoring-framework` | Fit score weights / explanation template |
| `hackscout://scout-agents` | Agent catalog guidance |
| `hackscout://hackathons` | JSON list of known hackathons in local storage |

## Path A — scout agents (preferred for multi-step goals)

1. Call `list_scout_agents` to see roles, modes, and required args.
2. Profile the project once: `analyze_project(...)` → keep `project_id`.
3. Run an agent:

   ```text
   run_scout_agent(
     agent_id="submission_advisor",
     mode="oracle",
     project_id="<id>",
     goal="Pick the best hackathon and a win plan"
   )
   ```

4. Re-fetch with `get_scout_run(run_id)` if you need the job later.

| Goal | Agent | Mode |
|------|--------|------|
| Find events | `opportunity_scout` | `quick` / `deep` |
| Score one target | `fit_strategist` | `quick` / `deep` |
| Gallery crowding | `gallery_intel` | `deep` |
| Past winner inspo | `winner_coach` | `deep` |
| Full win plan | `submission_advisor` | `oracle` |

**Agno on Azure (optional):** set `AGNO_MODEL_PROVIDER=azure_openai` (default) plus `AZURE_OPENAI_API_KEY`, `AZURE_OPENAI_ENDPOINT`, and `AZURE_OPENAI_DEPLOYMENT`. Default model id is `gpt-4.1-nano` for low-latency tool loops. Without credentials, runners stay deterministic.

## Path B — atomic tools (precise single steps)

Typical builder loop:

```text
analyze_project(repo_url=..., pitch_text=...)
  → project_id

rank_best_targets(project_id, top_k=10)
  → ordered hackathons + score dims

suggest_track_strategy(project_id, hackathon_id)
  → track + positioning

build_winner_playbook(project_id, hackathon_id)
  → must-ship artifacts + inspo moves + judge checklist

extract_public_submissions(hackathon_id_or_url)
find_similar_submissions(project_id, hackathon_id_or_url)
suggest_differentiation_moves(project_id, hackathon_id_or_url)
```

Discovery helpers: `search_hackathons`, `get_hackathon_details`, `list_tracks`, `extract_rules_and_requirements`, `ingest_hackathon_url` (needs Firecrawl).

Monitoring: `watch_hackathon` → `refresh_gallery_state` / `diff_competitor_landscape` / `alert_submission_opportunity_changes`.

Full catalog: [tools.md](tools.md).

## Live enrichment (optional)

| Key | Enables |
|-----|---------|
| `FIRECRAWL_API_KEY` | `ingest_hackathon_url`, richer rules refresh |
| `TINYFISH_API_KEY` | Live `extract_public_submissions` when `use_live_extraction=true` |
| `APODEX_API_KEY` | Extra signals on `score_project_fit(..., enrich=true)` / agent `enrich=true` |

If a key is missing, tools return guidance or seed/stored data instead of inventing results.

## Storage

SQLite at `HACKSCOUT_DB_PATH` (default `./data/hackscout.db`). Seed data is ensured on first tool use. The `data/` directory is gitignored — local only.

## Guardrails

- Competitor intelligence uses **public** gallery pages only.
- Winner playbooks are strategy/inspiration — adapt patterns; don’t copy brands or private assets.
- Prefer citing tool outputs over hallucinating hackathon lists when the DB is empty (it shouldn’t be after seed).

## Troubleshooting

| Symptom | Check |
|---------|--------|
| Client can’t start server | Absolute `--directory`; `uv` on PATH; Python 3.12+ |
| Empty / tiny hackathon set | Seed should load automatically; wipe corrupt DB or delete `data/hackscout.db` and retry |
| Agents feel “dumb” | Expected without Azure/OpenAI — deterministic fallback; configure `AZURE_OPENAI_*` for Agno |
| Gallery extraction thin | Set `TINYFISH_API_KEY` and `use_live_extraction=true`, or rely on seed submissions |
| Ingest fails | Needs `FIRECRAWL_API_KEY`; otherwise use seed IDs from `search_hackathons` |
