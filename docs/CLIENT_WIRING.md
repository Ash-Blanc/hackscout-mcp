# HackScout MCP — client wiring

Local **stdio** registration used for Grok, Codex, Cursor, and agy (Antigravity).  
API keys load from the repo `.env` (server resolves project-root dotenv even if cwd differs).

## Shared command

```bash
uv run --directory /home/ash/lab/hackscout-mcp hackscout-mcp
```

Optional env:

| Variable | Purpose |
|----------|---------|
| `HACKSCOUT_DB_PATH` | SQLite path (clients use `data/hackscout_clients.db`) |
| `HACKSCOUT_LOG_LEVEL` | `INFO` / `WARNING` |

## Where it was wired

| Client | Config path | Verified |
|--------|-------------|----------|
| **Hermes** | `~/.hermes/config.yaml` + `~/.hermes/profiles/supreme/config.yaml` → `mcp_servers.hackscout` | `hermes mcp test hackscout` → **28 tools** |
| **Codex CLI** | `~/.codex/config.toml` → `[mcp_servers.hackscout]` | `codex mcp list` → enabled |
| **cursor-agent / agent** | `~/.cursor/mcp.json` (both bins share Cursor Agent) | config present |
| **Cursor IDE (project)** | `hackscout-mcp/.cursor/mcp.json` | config present |
| **agy / Antigravity** | `~/.gemini/**/mcp_config.json` (cli, ide, config, backup) | config present |
| **Grok Build** | `~/.grok/config.toml` → `[mcp_servers.hackscout]` | config present |

### Hermes YAML shape

```yaml
mcp_servers:
  hackscout:
    command: uv
    args:
      - run
      - --directory
      - /home/ash/lab/hackscout-mcp
      - hackscout-mcp
    env:
      HACKSCOUT_DB_PATH: /home/ash/lab/hackscout-mcp/data/hackscout_clients.db
      HACKSCOUT_LOG_LEVEL: INFO
    timeout: 180
    connect_timeout: 90
    enabled: true
```

```bash
hermes mcp list
hermes mcp test hackscout
```

## After wiring

Restart the client so it re-spawns MCP:

- Grok: new session / reload MCP
- Codex: restart CLI or `codex` session
- Cursor: MCP reload / window reload
- agy: restart CLI / IDE

## Verify matrix (automated)

```bash
cd /home/ash/lab/hackscout-mcp
uv run python scripts/tool_matrix.py
# report: docs/TOOL_MATRIX_REPORT.md
```

Layers:

1. **In-process** FastMCP Client (protocol API)
2. **Real stdio** subprocess — same command the IDEs/CLIs use

## Manual smoke (any client)

1. `list_scout_agents`
2. `analyze_project` on a local repo URL
3. `rank_best_targets` / `suggest_track_strategy`
4. `extract_public_submissions` for a live event
5. `run_scout_agent` (`fit_strategist`, mode `quick`)
