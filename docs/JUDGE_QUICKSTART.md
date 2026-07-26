# Judge quickstart (≤5 minutes)

HackScout is a **FastMCP** server (Developer Tools). Preferred path: **local stdio**. Optional: remote HTTP.

## 1. Run locally

```bash
git clone https://github.com/Ash-Blanc/hackscout-mcp.git
cd hackscout-mcp
cp .env.example .env
# Optional but recommended for live discovery/gallery:
#   FIRECRAWL_API_KEY=…  TINYFISH_API_KEY=…
# Optional for LLM scout agents:
#   OPENAI_API_KEY=…  AGNO_MODEL_PROVIDER=openai  AGNO_MODEL_ID=gpt-5.6
uv sync
uv run hackscout-mcp
```

Health for HTTP mode only: `HACKSCOUT_TRANSPORT=http uv run hackscout-mcp` → `GET /health`.

## 2. Connect an MCP client (Cursor / Claude / Codex)

```json
{
  "mcpServers": {
    "hackscout": {
      "command": "uv",
      "args": ["run", "--directory", "/absolute/path/to/hackscout-mcp", "hackscout-mcp"],
      "env": {
        "HACKSCOUT_DB_PATH": "/absolute/path/to/hackscout-mcp/data/hackscout_judge.db"
      }
    }
  }
}
```

## 3. Minimal demo flow (tools)

1. `ingest_hackathon_url` → `https://openai.devpost.com/`
2. `analyze_project` → this repo URL or a short pitch about an MCP agent product
3. `rank_best_targets` / `suggest_track_strategy` → expect **Developer Tools** framing
4. `list_scout_agents` → `run_scout_agent` (`gallery_intel` or `fit_strategist`, mode `quick`)
5. `discover_public_gallery` → `extract_public_submissions` (empty gallery is OK if `ok: true`)

Offline without API keys:

```bash
uv run python scripts/demo_flow.py
```

## 4. Resources & prompts

- Resources: `hackscout://version`, `hackscout://scoring-framework`, `hackscout://scout-agents`, `hackscout://hackathons`
- Prompts: track strategy, differentiation, fit explanation, winner playbook (see MCP `list_prompts`)

## 5. What “good” looks like

- Live search never returns synthetic demo fixtures unless `include_demo=true`
- Fit scores include dimension breakdown + explanation
- Scout agents return `run_id` + structured report (or honest partial)
- Gallery extract either returns public cards or a clear empty/error without silent cache lies

## 6. Codex + GPT-5.6 evidence

See [BUILD_WEEK_DELTA.md](./BUILD_WEEK_DELTA.md) for prior vs new work and the `/feedback` Session ID.
