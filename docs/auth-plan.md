# Auth plan — Clerk for web + remote MCP

**Status:** deploy scaffolding done (HTTP + bearer interim). Clerk is the **next** implementation phase after a public Fly/Render URL is live.

## Goals

1. Website login with Google (and optionally GitHub) via **Clerk**
2. Same identity protects **remote MCP** used from Cursor / Claude / agents
3. Avoid building API-key CRUD for v1

## Why not FastMCP Cloud / Prefect?

Managed FastMCP/Prefect Cloud is optional convenience. For cost and control we self-host:

| Phase | Host | Auth |
|-------|------|------|
| Now | **Fly.io** (or Render Starter) | `HACKSCOUT_BEARER_TOKEN` |
| Next | same | **Clerk JWT / OAuth** |

See [deploy.md](./deploy.md).

## Architecture (target)

```
┌──────────────┐   Google OAuth    ┌─────────┐
│  web (Vite)  │ ───────────────►  │  Clerk  │
│  /auth, /dash│ ◄── session JWT ─ └────┬────┘
└──────────────┘                        │
                                        │ verify JWT
┌──────────────┐   Bearer JWT           ▼
│ MCP client   │ ────────────────►  FastMCP HTTP
│ Cursor, etc. │                    /mcp  + /health
└──────────────┘
```

## Phases

### Phase A — Deploy remote MCP ✅ (in repo)

- [x] `HACKSCOUT_TRANSPORT=http`
- [x] `/health` probe
- [x] Docker + `fly.toml` + `render.yaml`
- [x] Interim bearer middleware
- [ ] You: `fly deploy` (needs your Fly account)

### Phase B — Clerk on the website

The Vite website and its Clerk integration live in
[hackscout-web](https://github.com/Ash-Blanc/hackscout-web). Configure
`VITE_CLERK_PUBLISHABLE_KEY` in that repository's Cloudflare Pages build
environment and allow the Pages URL in Clerk before enabling the account and
dashboard views.

### Phase C — MCP auth via Clerk

1. Gateway validates Clerk session JWT (or OAuth access token)
2. Map `sub` → workspace / user row
3. Dashboard “Connect MCP” shows:
   - Remote URL `https://…/mcp`
   - How to attach the token (or OAuth connect button when clients support it)
4. Deprecate static `HACKSCOUT_BEARER_TOKEN` for public use (keep as break-glass optional)

### Phase D — Optional later

- Organizations / team workspaces
- Per-user rate limits
- Optional long-lived API keys for power users only

## Decision summary

| Question | Answer |
|----------|--------|
| Need auth on remote MCP? | **Yes** |
| Build API keys now? | **No** |
| Website + identity | **Clerk** (Google etc.) |
| Host MCP | **Fly.io** preferred; not Prefect Cloud |
| Interim secret | `HACKSCOUT_BEARER_TOKEN` until Clerk JWT |
