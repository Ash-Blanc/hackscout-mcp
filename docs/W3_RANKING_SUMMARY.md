# W3 Ranking summary (Codex worker)

**Session:** `019f7f46-a529-7043-aa7d-d5b24761671a` (gpt-5.6-terra)

## Problem
Scraped OpenAI Build Week tracks often have empty `keywords`. Old `_best_track` then scored every track near zero and picked the first consumer track (**Apps for Your Life**) for MCP/agent projects.

## Fix
- Developer-tooling / AI affinity boosts for stacks like mcp, fastmcp, agents, openai
- Name-based track signals for Developer Tools / DevOps / plugin / testing / security
- Canonical dedupe of near-identical track names (e.g. Work and productivity vs Work & Productivity)
- Regression test: Build Week-like fixture → MCP project maps to Developer Tools

## Verify
`uv run pytest tests/test_ranking.py -q`
