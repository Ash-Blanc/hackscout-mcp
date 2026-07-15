# Prefer specialized scout agents (Agno)

HackScout runs scout roles on the **Agno** framework (`Agent` / `Team`) with
HackScout domain tools, inspired by Nia’s specialized-agent pattern (docs.trynia.ai):

1. **Agno Agents** with scoped tools + instructions (not one mega tool).
2. **Agno Team** (`submission_advisor`) in coordinate mode for multi-agent plans.
3. **Modes**: `quick` → `deep` → `oracle` (research ladder).
4. **Structured `ScoutReport`** via Agno `output_schema`.
5. **Grounded tools** over HackScout storage — no invented hackathons/winners.
6. **Fallback**: deterministic runners if no LLM API key is set.

Configure any LLM provider via `.env` (see `docs/llm-providers.md`):

- Azure: `AGNO_MODEL_PROVIDER=azure_openai` + `AZURE_OPENAI_*`
- OpenRouter: `AGNO_MODEL_PROVIDER=openrouter` + `OPENROUTER_API_KEY`
- OpenAI-compatible: `AGNO_MODEL_PROVIDER=openai_compatible` + `OPENAI_COMPATIBLE_BASE_URL`
- Also: `openai`, `anthropic`, `google`

## When to use which

| Goal | Agent | Mode |
|------|--------|------|
| Find events | `opportunity_scout` | quick/deep |
| Score one target | `fit_strategist` | quick/deep |
| Live gallery crowding | `gallery_intel` | deep |
| Past winner inspo | `winner_coach` | deep |
| Full win plan | `submission_advisor` | oracle |

Atomic tools remain for precise single steps after an agent report.
