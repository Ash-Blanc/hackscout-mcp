# OpenAI Build Week — prior vs new work

**Hackathon:** [OpenAI Build Week](https://openai.devpost.com/)  
**Track:** Developer Tools  
**Deadline:** 2026-07-21 17:00 PT  
**Repo:** [Ash-Blanc/hackscout-mcp](https://github.com/Ash-Blanc/hackscout-mcp)

This document satisfies the pre-existing-project rule: work that existed before the Submission Period (started 2026-07-13) vs meaningful extensions built with **Codex + GPT-5.6** during Build Week.

## Prior work (before / outside Submission Period core)

HackScout MCP already shipped as a public FastMCP server:

- 28 MCP tools across discovery, project analysis, fit scoring, winner playbooks, gallery intel, monitoring
- 5 scout agents (Agno + deterministic fallbacks)
- Resources (`hackscout://…`) and prompts for fit, track strategy, differentiation, winner playbook
- Live verification policy (no silent demo leaks into live search)
- Optional Firecrawl / TinyFish / multi-provider LLM wiring
- Deploy paths (Horizon / Fly / Render) documented

Initial public release and deploy work are on `main` history through early commits (see `git log`).

## Build Week deltas (Codex + GPT-5.6)

> Fill each row as workers land changes. Prefer dated commits + Codex `/feedback` Session ID.

| When (UTC) | Area | What changed | Evidence |
|---|---|---|---|
| 2026-07-20 | Dogfood harness | Local `scripts/live_smoke.py` + `scripts/dogfood.py`; reports in `docs/` | `scripts/*`, `docs/DOGFOOD_REPORT.md` |
| 2026-07-20 | Gallery reliability | Empty→`ok:true`/`count:0`; structured errors; no silent cache-as-live; URL validation; tests | Codex W1 `019f7f46-a51a-7d00-8261-5a96b24cf542` · `docs/W1_GALLERY_SUMMARY.md` |
| 2026-07-20 | Scout agents 5/5 quick | JSON recovery, 20s quick timeout + retry, deterministic fallback on provider failures | Codex W2 `019f7f46-a523-7ba1-a488-a4357bdaef4b` · `docs/W2_AGENTS_SUMMARY.md` |
| 2026-07-20 | Ranking / track pick | MCP/agent stacks → **Developer Tools**; track name signals + dedupe | Codex W3 `019f7f46-a529-7043-aa7d-d5b24761671a` · `docs/W3_RANKING_SUMMARY.md` |
| 2026-07-20 | Judge path | `docs/JUDGE_QUICKSTART.md` + Codex MCP snippets | Orchestrator |
| 2026-07-20 | Primary packaging | Project-local Codex guidance; offline `scripts/judge_smoke.py`; README Developer Tools framing; healthy empty-gallery dogfood criterion | Primary Codex session; `uv run python scripts/judge_smoke.py` |
| 2026-07-20 | Client wiring | Wired HackScout stdio into Grok, Codex, Cursor (project+global), agy/Antigravity MCP configs | `docs/CLIENT_WIRING.md` |
| 2026-07-20 | Full MCP matrix | All 28 tools + resources + prompts via in-process **and** real stdio client | `docs/TOOL_MATRIX_REPORT.md` (82/0) |

### Codex usage

- **CLI:** `codex` 0.144.x with model **GPT-5.6** (`gpt-5.6-terra` — note: bare `gpt-5.6` is rejected for ChatGPT-auth Codex accounts).
- **Primary Session ID (use this on Devpost — packaging + integration thread):**  
  `019f7f4b-8dd8-7a60-89d2-4e81a58e46f2`  
  Confirm with `codex resume 019f7f4b-8dd8-7a60-89d2-4e81a58e46f2` then run `/feedback` if the form requires the feedback-tool export format.
- **Parallel worker sessions** (`codex exec`, 2026-07-20):
  - W1 gallery: `019f7f46-a51a-7d00-8261-5a96b24cf542`
  - W2 agents: `019f7f46-a523-7ba1-a488-a4357bdaef4b`
  - W3 ranking: `019f7f46-a529-7043-aa7d-d5b24761671a`
  - Model probe: `019f7f45-81d0-73e0-bdb4-d32113ba5126`

### GPT-5.6 usage

1. **Build-time:** majority of Build Week code deltas authored in Codex on GPT-5.6.
2. **Runtime (optional / preferred for demo):** Agno scout agents can target OpenAI GPT-5.6 family via `AGNO_MODEL_PROVIDER=openai` + `AGNO_MODEL_ID=gpt-5.6*` when `OPENAI_API_KEY` is set. Without keys, deterministic fallbacks still run for offline judges.

## How to verify deltas locally (stdio first)

```bash
cp .env.example .env   # add Firecrawl/TinyFish/OpenAI as available
uv sync
uv run pytest -q
uv run python scripts/judge_smoke.py  # offline; asserts Developer Tools wins
uv run python scripts/live_smoke.py
uv run python scripts/dogfood.py
# MCP stdio
uv run hackscout-mcp
```

See [JUDGE_QUICKSTART.md](./JUDGE_QUICKSTART.md).

## Submission notes (copy into Devpost / README)

- **Category:** Developer Tools — MCP server for agentic hackathon intelligence workflows.
- **Not** a consumer “Apps for Your Life” app; framing is tooling for builders and agent runtimes.
- Judges can test without rebuilding: stdio MCP client config + optional hosted `/mcp` URL once remote smoke is green.
