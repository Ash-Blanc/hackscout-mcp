# Contributing to HackScout

Thanks for showing up. HackScout is intentionally small: an MCP surface over scoring, public gallery intel, and scout agents. Contributions that keep that focus sharp are the most useful.

## Before you start

1. Skim [README.md](README.md) and [docs/architecture.md](docs/architecture.md).
2. Run the offline path so you know what “working” looks like:

   ```bash
   uv sync --extra dev
   uv run pytest
   uv run python scripts/demo_flow.py
   ```

3. Prefer a short issue or draft PR note over a surprise mega-refactor.

## Good first contributions

- Tests for ranking, embeddings, winner playbook, or scout agent fallbacks
- Clearer tool docstrings / resource text (agents read these)
- Seed data for ended events with real public winners (attribution + links)
- Docs fixes and usage examples that match current tool names
- Small bugfixes with a failing test when practical

## What we care about

**Do**

- Keep competitor intel on **public** pages only — no auth bypass, no scraping behind login
- Preserve explainable scoring (weights stay transparent; don’t hide magic numbers)
- Match existing style: typed Pydantic models, thin MCP tools, logic in `services/` / `agents/`
- Add or update tests when you change scoring, similarity, or agent orchestration
- Keep PRs focused — one idea per PR when you can

**Don’t**

- Vendor large proprietary datasets or private gallery dumps
- Add heavy ML stacks without a clear win over the current lightweight embeddings path
- Expand scope into “yet another hackathon aggregator” without fit/strategy value
- Commit `.env`, API keys, or local `data/*.db`

## Dev setup

```bash
git clone https://github.com/Ash-Blanc/hackscout-mcp.git
cd hackscout-mcp
cp .env.example .env   # keys optional
uv sync --extra dev
uv run hackscout-mcp   # stdio MCP server
```

Optional live integrations: `FIRECRAWL_API_KEY`, `TINYFISH_API_KEY`, `APODEX_API_KEY`, and any Agno LLM provider (OpenRouter, OpenAI-compatible, Azure, … — see [docs/llm-providers.md](docs/llm-providers.md)). Everything important should still work offline via seed data.

### Where code lives

| Area | Path |
|------|------|
| MCP registration | `app/main.py`, `app/tools/*` |
| Domain logic | `app/services/*` |
| Scout agents | `app/agents/*` |
| Models / storage | `app/models/*`, `app/storage/*` |
| Prompts / resources | `app/prompts/*` |

New atomic capability → usually a tool in `app/tools/` + service helper + test.  
New multi-step role → agent registry + runner/factory, not a kitchen-sink tool.

## PR checklist

- [ ] `uv run pytest` passes
- [ ] Tool/resource docs updated if the public surface changed
- [ ] No secrets or local DB files
- [ ] Short description of *why* the change exists

## Style notes

- Python 3.12+, type hints on public functions
- Prefer small, boring diffs over clever abstractions
- Docstrings on `@mcp.tool` handlers are part of the product — agents and humans both read them

## Conduct

Be direct, kind, and specific in reviews. Assume good intent; critique code, not people. Harassment or bad-faith scraping proposals get closed.

## License

By contributing, you agree your work is licensed under the same [MIT License](LICENSE) as the project.

Questions? Open an issue — half-formed ideas are fine if the problem is clear.
