# W2 scout reliability

Previously, a provider could return `Connection error` or a timeout message as
the report body, while JSON recovery only handled one fenced/bare shape. A
quick run could therefore look successful but contain no usable scout report.

Scout runtime now retries one transient Agno failure, caps quick provider runs
at 20 seconds, and falls back to the existing deterministic runner. It also
recovers fenced JSON, JSON carried in tool-call arguments, and safely closable
truncated JSON into a clean partial report. `output_schema`/`response_format`
provider incompatibilities bypass retry and fall back immediately; tool-backed
factory agents continue to request JSON through instructions rather than an
incompatible schema option.

Demo:

```bash
uv run pytest tests/test_scout_agents.py -q
```

For a live fallback demonstration, configure an unavailable provider and run
any `run_scout_agent(..., mode="quick")`; the result has
`engine="deterministic_fallback"`, a normal structured report, and an
`agno_error` diagnostic rather than an error-only report body.
