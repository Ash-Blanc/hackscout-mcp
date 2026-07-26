# HackScout MCP — Round 13 Architectural Refactoring Review

You are reviewing the HackScout MCP codebase at /home/ash/lab/hackscout-mcp.
This is a FastMCP-based hackathon intelligence server with ~26 tools, 6 prompts, and an innovation metrics framework with 10 custom metrics.

## Context (already implemented across Rounds 1-12)

- **MCP Layer**: FastMCP server in `app/main.py` with resources, prompts, tools. Transport: stdio or HTTP/SSE.
- **Tools**: 7 modules (discovery, project_analysis, fit_scoring, competitor_intel, winner_playbook, scout_agents, monitoring) registered via `app/tools/__init__.py:register_all()`.
- **Services**: ranking (weighted fit formula + clustering), innovation_metrics (10-metric registry), gallery_extraction, embeddings, seed_data.
- **Agents**: Agno-based scout agents (submission_advisor, fit_strategist, gallery_intel, opportunity_scout, winner_coach) with deterministic fallback runners.
- **Models**: Pydantic models for Hackathon, Track, ProjectProfile, PublicSubmission, FitScore.
- **Storage**: SQLite via `Repository` class with JSON column blobs.
- **Innovation Metrics Registry**: 10 composable metrics in `app/services/innovation_metrics.py` — a dict-based registry (`INNOVATION_METRICS`) with `register()`, each function takes (project, hackathon, submissions?) and returns `{score, components, rationale}`.
- **Fit Formula**: 6 dimensions + innovation_index (0.18 weight) → overall score.
- **Config**: pydantic-settings with many cloud LLM providers and API keys.
- **Prompts**: Markdown prompt files in `app/prompts/` loaded via `load_prompt()`.

## Your Task

Analyze the codebase architecture and produce structured recommendations in three areas.

DO NOT modify any source files. ONLY produce analysis and recommendations.

### Area 1: Long-Term Structural Improvements

Identify the top 5 structural concerns that will become bottlenecks as the project scales to:
- 50+ tools
- 50+ metric formulas
- Multiple storage backends (not just SQLite)
- Multiple agent frameworks (not just Agno)
- Real-time submission monitoring
- Multi-tenancy (different users seeing different hackathons)

For each concern, describe:
- Current design pattern and where it breaks
- Recommended refactoring pattern
- Implementation path (concrete file moves or abstractions to introduce)
- What NOT to do (anti-patterns to avoid)

### Area 2: Evolving the Innovation Metrics Framework

The current framework has 10 metrics registered via a dict registry. Analyze:

- **Strengths to preserve**: the composable function pattern, per-metric rationale, component breakdown
- **Gaps to address**: no versioning of metrics, hardcoded weights in two places (INNOVATION_SUB_WEIGHTS in ranking.py and INNOVATION_METRICS weight field), no metric lineage tracking, no calibration/validation harness, no A/B testing framework for weight tuning
- **Future-proofing ideas**:
  - Plugin architecture for third-party metric authors
  - Metric dependency graph (metric A feeds metric B)
  - Temporal decay of stale metrics (last calibrated date)
  - Ensemble scoring vs weighted average
  - Metric test harness with known ground-truth test projects
  - Automated weight optimization (Bayesian, grid search, or RL-based)
- **Recommendation**: Propose a concrete evolution from dict registry to a `MetricPlugin` protocol/ABC that enables registration, versioning, calibration, and pluggability.

### Area 3: Differentiation Patterns — What Makes This MCP Server Unique

HackScout MCP competes with other hackathon-scoring tools. Analyze:

- **Current differentiation**: Markdown prompt resources (transparent scoring), composable innovation metrics, Agno-based scout agents with fallback runners, gallery saturation analysis, competitive moat detection
- **Missed opportunities**: where the architecture could lean harder into differentiation:
  - "Explainable scoring" as a product differentiator — full transparency via MCP resources
  - "Agent-native scoring" — each metric as its own MCP tool
  - "Live gallery surveillance" — delta detection rather than one-off extracts
  - "Cross-event pattern mining" — insights from 100+ hackathons
  - "Sponsor-specific recommendation engines" — sponsor as a first-class user, not just a field on Track
- **Moat analysis**: What architectural choices create a structural moat that competitors cannot easily replicate?
- **Recommendation**: Propose 3 concrete architectural patterns or tool designs that would make HackScout uniquely defensible vs. a competitor building "the same thing" in 2 weeks.

## Output Format

Produce a structured markdown report with these sections:

```markdown
# HackScout MCP — Architecture Review (Round 13)

## 1. Long-Term Structural Improvements
... (5 items, each with concern/pattern/path/avoid)

## 2. Innovation Metrics Framework Evolution
... (current strengths, gaps, evolution proposal, concrete ABC/plugin design)

## 3. Differentiation & Moat
... (current differentiators, missed opportunities, 3 concrete defensive patterns)
```

Be specific. Reference actual file paths, function signatures, and pattern names. Recommend concrete refactors, not platitudes.
