# HackScout MCP — Codex guidance

HackScout is a **Developer Tools** FastMCP server: it gives builders and agent
runtimes hackathon discovery, fit scoring, track strategy, and public-gallery
intelligence. Keep that framing in product copy and demos.

## Local workflow

```bash
uv sync --extra dev
uv run pytest -q
uv run python scripts/judge_smoke.py
uv run python scripts/demo_flow.py
```

Run the stdio server with `uv run hackscout-mcp`. To dogfood it from Codex,
copy `docs/codex-mcp.toml.snippet` into a Codex config and replace `ABS_PATH`
with this repository's absolute path. Use a separate `HACKSCOUT_DB_PATH` for
experiments so local demo data does not affect another run.

## Safety and verification

- The offline demo and `judge_smoke.py` must not require API keys or network.
- Live gallery results may be empty: `ok: true`, `source: live_empty`, and
  `count: 0` is healthy. Do not label cached records as a live extraction.
- Keep live discovery separate from synthetic fixtures (`include_demo=true` is
  an explicit local-demo opt-in).
- Do not deploy, commit, or push unless the user explicitly asks.
