# Deploying HackScout MCP (remote HTTP)

## Recommendation

| Host | Best for | Approx cost | Notes |
|------|----------|-------------|--------|
| **Prefect Horizon** (try first) | Fastest free remote URL + built-in OAuth | **Free** personal tier | GitHub → deploy in ~60s. See **[horizon.md](./horizon.md)** |
| **Fly.io** | Self-host control + cheap auto-stop | ~$0–5/mo low traffic | Full control; pair with Clerk later |
| **Render Starter** | Simple always-on | ~$7/mo | Free tier sleeps (awkward for MCP) |
| **Railway Hobby** | Git push UX | $5/mo floor | Easy secrets |

**Want to try managed first?** → **[docs/horizon.md](./horizon.md)** (Prefect Horizon / FastMCP Cloud).

**Want full control later?** → Fly.io section below (not required for Horizon).

## Deploy source branch (all providers)

Use the generated `mcp-deploy` branch for cloud hosts that let you select a Git
branch. It is an MCP-only snapshot of `main`: website-only updates do not change
the branch or trigger a server build. The GitHub workflow that publishes it is
documented in [horizon.md](./horizon.md#provider-neutral-deployment-branch); it
is intentionally not Horizon-specific, so the same branch can be selected when
moving to Fly, Render, Railway, or another provider. Horizon follows a
repository's default branch, so it needs a small deployment-mirror repository
instead; see the Horizon documentation.

**Pick Fly.io** unless you strongly prefer Render’s dashboard. MCP wants a process
that can accept HTTP; serverless (Vercel/Lambda) is a poor fit for streamable MCP.

```
Cursor / Claude / agents
        │  HTTPS + Bearer (interim)
        ▼
  Fly / Render  ──►  FastMCP HTTP  /mcp
        │
        ▼
   SQLite volume + optional OpenRouter / Firecrawl keys
```

Later: replace bearer token with **Clerk OAuth / JWT** (website login + MCP auth).

---

## What was added in-repo

| File | Purpose |
|------|---------|
| `Dockerfile` | Production image; exposes `:8000`, `/health` |
| `fly.toml` | Fly.io app, auto-stop, 512MB shared CPU, `/data` volume |
| `render.yaml` | Render Blueprint (Docker web service) |
| `HACKSCOUT_TRANSPORT=http` | Remote mode (default remains `stdio` locally) |

Local still works unchanged:

```bash
uv run hackscout-mcp   # stdio
```

Remote mode:

```bash
HACKSCOUT_TRANSPORT=http HACKSCOUT_PORT=8000 uv run hackscout-mcp
# GET  http://127.0.0.1:8000/health
# MCP  http://127.0.0.1:8000/mcp
```

---

## 1) Deploy on Fly.io (recommended)

### Prerequisites

- [flyctl](https://fly.io/docs/flyctl/install/) installed and logged in: `fly auth login`
- Docker available (Fly builds remotely if you prefer)

### First deploy

```bash
# From repo root
fly apps create hackscout-mcp   # pick a unique name if taken
# If you renamed the app, set app = "your-name" in fly.toml

# Create the SQLite volume (once)
fly volumes create hackscout_data --region iad --size 1

# Secrets (never commit these)
fly secrets set \
  HACKSCOUT_BEARER_TOKEN="$(openssl rand -hex 24)" \
  AGNO_MODEL_PROVIDER=openrouter \
  AGNO_MODEL_ID=openai/gpt-4.1-nano \
  OPENROUTER_API_KEY=sk-or-...

# Optional live ingestion
# fly secrets set FIRECRAWL_API_KEY=...

fly deploy
```

### Check

```bash
fly status
curl -s https://hackscout-mcp.fly.dev/health | jq .
```

### Client config (remote)

```json
{
  "mcpServers": {
    "hackscout": {
      "url": "https://hackscout-mcp.fly.dev/mcp",
      "headers": {
        "Authorization": "Bearer YOUR_HACKSCOUT_BEARER_TOKEN"
      }
    }
  }
}
```

> Exact remote MCP client schema varies by host (Cursor, Claude, etc.). Use the
> HTTPS URL + bearer header when the client supports streamable HTTP / remote MCP.
> Until Clerk is live, treat the bearer token like a password.

### Cost tips

- `auto_stop_machines = "stop"` + `min_machines_running = 0` keeps idle cost near zero
- First request after stop has a cold start (seconds)
- For demos during a hackathon, set `min_machines_running = 1` so it stays warm

---

## 2) Deploy on Render

1. New → Blueprint → connect this repo (`render.yaml`)
2. Set `OPENROUTER_API_KEY` (and optional `FIRECRAWL_API_KEY`) in the dashboard
3. Copy generated `HACKSCOUT_BEARER_TOKEN`
4. Open `https://<service>.onrender.com/health`

**Free plan** spins down after idle; next MCP call is slow or flaky. Prefer **Starter**
for anything you share with others, or use Fly instead.

---

## 3) Env reference (remote)

| Variable | Default | Notes |
|----------|---------|--------|
| `HACKSCOUT_TRANSPORT` | `stdio` | Set `http` in containers |
| `HACKSCOUT_HOST` | `0.0.0.0` | Bind all interfaces in Docker |
| `HACKSCOUT_PORT` | `8000` | Must match platform internal port |
| `HACKSCOUT_HTTP_PATH` | `/mcp` | MCP endpoint path |
| `HACKSCOUT_DB_PATH` | `./data/...` | Use `/data/hackscout.db` with a volume |
| `HACKSCOUT_BEARER_TOKEN` | empty | **Set before public URL** |
| LLM / Firecrawl keys | empty | Optional; demo fixtures work without them, but live event ingestion needs Firecrawl |

Bearer enforcement is intentionally thin until Clerk. Do not leave a public URL
without `HACKSCOUT_BEARER_TOKEN`.

---

## Roadmap after deploy

1. **This phase** — remote MCP on Fly/Render + shared bearer  
2. **Clerk** — Google (etc.) login on the website  
3. **MCP auth** — verify Clerk JWT (or OAuth) instead of static bearer  
4. **Dashboard** — “Connect MCP” shows personal endpoint + auth state  

See [architecture.md](./architecture.md) for product shape; Clerk wiring is the next
implementation PR after a healthy `/health` on a public host.

---

## Local smoke test (HTTP)

```bash
# terminal 1
HACKSCOUT_TRANSPORT=http \
HACKSCOUT_BEARER_TOKEN=dev-secret \
uv run hackscout-mcp

# terminal 2
curl -s http://127.0.0.1:8000/health
```
