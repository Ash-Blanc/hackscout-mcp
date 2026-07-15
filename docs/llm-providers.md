# LLM providers for scout agents

HackScout’s Agno scout agents need an LLM only for orchestration. Atomic MCP tools work without any model key. If no provider is configured, agents fall back to **deterministic runners**.

Set these in `.env` (see [`.env.example`](../.env.example)):

```bash
AGNO_MODEL_PROVIDER=<provider>
AGNO_MODEL_ID=<model-id>
```

## Quick matrix

| `AGNO_MODEL_PROVIDER` | What it uses (Agno) | Required env |
|-----------------------|---------------------|--------------|
| `azure_openai` (default) | `AzureOpenAI` | `AZURE_OPENAI_API_KEY`, `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_DEPLOYMENT` |
| `azure_foundry` | `AzureAIFoundry` | `AZURE_API_KEY`, `AZURE_ENDPOINT` |
| `openrouter` | `OpenRouter` | `OPENROUTER_API_KEY` |
| `openai_compatible` | `OpenAILike` | `OPENAI_COMPATIBLE_BASE_URL` + API key |
| `openai` | `OpenAIChat` | `OPENAI_API_KEY` |
| `anthropic` | `Claude` | `ANTHROPIC_API_KEY` |
| `google` | `Gemini` | `GOOGLE_API_KEY` |
| `azure_foundry_claude` | Azure Foundry Claude | Foundry Claude resource env |

Aliases: `custom` / `openai_like` / `compatible` → `openai_compatible`; `azure` → `azure_openai`; `foundry` → `azure_foundry`.

## OpenRouter

```bash
AGNO_MODEL_PROVIDER=openrouter
AGNO_MODEL_ID=openai/gpt-4.1-nano
OPENROUTER_API_KEY=sk-or-...
# optional:
# OPENROUTER_BASE_URL=https://openrouter.ai/api/v1
```

Use OpenRouter’s full model slugs (e.g. `anthropic/claude-sonnet-4`, `google/gemini-2.0-flash-001`). Prefer models with strong **tool calling** for scout agents.

## Any OpenAI-compatible API

Works for Together, Fireworks, Groq (OpenAI mode), LiteLLM proxy, vLLM, LocalAI, Ollama (`/v1`), etc.:

```bash
AGNO_MODEL_PROVIDER=openai_compatible
AGNO_MODEL_ID=meta-llama/Meta-Llama-3.1-70B-Instruct-Turbo
OPENAI_COMPATIBLE_BASE_URL=https://api.together.xyz/v1
OPENAI_COMPATIBLE_API_KEY=...
```

Ollama example:

```bash
AGNO_MODEL_PROVIDER=openai_compatible
AGNO_MODEL_ID=llama3.1
OPENAI_COMPATIBLE_BASE_URL=http://localhost:11434/v1
OPENAI_COMPATIBLE_API_KEY=ollama
```

Rules of thumb:

- Base URL should include the `/v1` suffix if the server expects OpenAI paths (`/v1/chat/completions`).
- If `OPENAI_COMPATIBLE_API_KEY` is empty, `OPENAI_API_KEY` is used as a fallback.
- The model must support **function/tool calling** for Agno agents to work well.

## Azure OpenAI / Foundry (default)

```bash
AGNO_MODEL_PROVIDER=azure_openai
AGNO_MODEL_ID=gpt-4.1-nano
AZURE_OPENAI_API_KEY=...
AZURE_OPENAI_ENDPOINT=https://YOUR_RESOURCE.openai.azure.com/
AZURE_OPENAI_DEPLOYMENT=gpt-4.1-nano
AZURE_OPENAI_API_VERSION=2024-10-21
```

Latency-oriented picks: `gpt-4.1-nano` (default), `gpt-4.1-mini`, then `gpt-5.4-nano` / `gpt-5-nano` if you accept reasoning latency.

## OpenAI platform

```bash
AGNO_MODEL_PROVIDER=openai
AGNO_MODEL_ID=gpt-4.1-nano
OPENAI_API_KEY=sk-...
# optional custom gateway that still uses OpenAI auth style:
# OPENAI_BASE_URL=https://my-proxy.example/v1
```

## Anthropic / Google

```bash
AGNO_MODEL_PROVIDER=anthropic
AGNO_MODEL_ID=claude-sonnet-4-5
ANTHROPIC_API_KEY=...
```

```bash
AGNO_MODEL_PROVIDER=google
AGNO_MODEL_ID=gemini-2.0-flash
GOOGLE_API_KEY=...
```

## Cursor MCP `env` block

You can pass provider env vars in the client config instead of only `.env`:

```json
{
  "mcpServers": {
    "hackscout": {
      "command": "uv",
      "args": ["run", "--directory", "/abs/path/to/hackscout-mcp", "hackscout-mcp"],
      "env": {
        "AGNO_MODEL_PROVIDER": "openrouter",
        "AGNO_MODEL_ID": "openai/gpt-4.1-nano",
        "OPENROUTER_API_KEY": "sk-or-..."
      }
    }
  }
}
```

## Verify

```bash
uv run fastmcp call app/main.py --target list_scout_agents
```

Check `engine.agno_enabled`, `engine.model_provider`, `engine.providers`, and credential flags (`openrouter_configured`, `openai_compatible_configured`, …) in the response.

Force deterministic mode (no LLM):

```bash
AGNO_FORCE_DETERMINISTIC=true
```
