# Deploy HackScout on Prefect Horizon (try first)

[Prefect Horizon](https://horizon.prefect.io) (formerly **FastMCP Cloud**) is the
managed host from the FastMCP team. **Personal tier is free** and includes OAuth for
MCP clients — ideal for a first remote URL before Fly/Render/Clerk.

> Horizon ignores `if __name__ == "__main__"`. It loads the FastMCP object
> (`app/main.py:mcp`). Seed data runs via the server **lifespan** on startup.

## Before you deploy

1. **Push this repo to GitHub** (Horizon clones from GitHub).

   ```bash
   git add -A
   git commit -m "Prepare remote HTTP MCP for Horizon and Fly"
   git push origin main
   ```

2. Confirm Horizon can see the server locally:

   ```bash
   uv run fastmcp inspect main.py
   # or explicitly:
   uv run fastmcp inspect main.py:mcp
   ```

   You should see ~26 tools, 6 prompts, resources.

3. Entrypoint for Horizon UI:

   | Field | Value |
   |-------|--------|
   | Entrypoint | `main.py` or `main.py:mcp` |
   | (also works) | `app/main.py:mcp` |

   **Do not** leave a bare path that isn’t the file exposing `mcp`.
   Root `main.py` re-exports `mcp` for Horizon’s default inspect step.

## Provider-neutral deployment branch

Horizon deploys every commit on the GitHub repository's **default branch**; its
hosted setup does not currently expose a branch selector or a path-based ignore
rule. This repository therefore publishes an MCP-only
`mcp-deploy` branch from `main` using
[`.github/workflows/sync-mcp-deploy.yml`](../.github/workflows/sync-mcp-deploy.yml).

- Changes under `web/` do **not** change `mcp-deploy`, so they cannot trigger an
  MCP deployment.
- The branch contains only the MCP runtime and deployment files—not the website,
  tests, or local project tooling.
- It is provider-neutral for hosts that allow choosing a branch (for example
  Fly, Render, Railway, or a replacement host).

The workflow runs when a runtime input changes (`app/`, `main.py`, dependency
files, or deployment configuration), then force-updates the generated branch to
that exact source revision. The repository’s Actions setting must allow workflow
write permissions for `github-actions[bot]` to push it.

### Use the deploy source with Horizon

Horizon cannot deploy this repository's non-default `mcp-deploy` branch directly.
The recommended path is a small private mirror repository (for example,
`hackscout-mcp-deploy`) whose default `main` branch contains the generated
MCP-only snapshot. Configure Horizon against that mirror's `main` branch, then
any provider can use the same repository later.

Keeping the application repository's default branch as `main` is intentional:
changing its default to `mcp-deploy` would make GitHub pull requests and normal
development target the generated deployment branch. Set up a cross-repository
credential before enabling the mirror sync; do not commit a token to this repo.

## Deploy steps (UI)

1. Open **[https://horizon.prefect.io](https://horizon.prefect.io)**  
2. Sign in with **GitHub**  
3. **Select repository** → `Ash-Blanc/hackscout-mcp` (or your fork)  
4. **Configure**  
   - **Server name**: e.g. `hackscout` → URL like `https://hackscout.fastmcp.app/mcp`  
   - **Entrypoint**: `main.py` (or `main.py:mcp`)  
   - **Authentication**: leave **enabled** on free tier (Horizon OAuth — good for testing)  
5. **Environment variables** (optional but useful):

   | Key | Example |
   |-----|---------|
   | `AGNO_MODEL_PROVIDER` | `openrouter` |
   | `AGNO_MODEL_ID` | `openai/gpt-4.1-nano` |
   | `OPENROUTER_API_KEY` | `sk-or-...` |
   | `FIRECRAWL_API_KEY` | optional |
   | `HACKSCOUT_DB_PATH` | `/tmp/hackscout.db` (ephemeral OK for demo) |

6. Click **Deploy Server** — usually under a minute  
7. Use Horizon **Inspector** / **ChatMCP** to smoke-test tools  
8. Copy the client snippet for Cursor / Claude

## Client connection

After deploy, Horizon shows a URL like:

```text
https://<your-server-name>.fastmcp.app/mcp
```

Free tier uses **Horizon’s OAuth** — follow their “Connect” instructions for Cursor/Claude
(not our `HACKSCOUT_BEARER_TOKEN`; that is for self-hosted Fly/Render only).

## Local check (same object Horizon loads)

```bash
# stdio still works for Cursor
uv run hackscout-mcp

# or via config
uv run fastmcp run fastmcp.json --transport http --port 8000
```

## If deploy fails

| Symptom | Fix |
|---------|-----|
| Can’t find server / “No server object in main.py” | Entrypoint must expose `mcp` — use `main.py` after re-export fix, or `app/main.py:mcp`. **Push to GitHub** then redeploy. |
| Import errors | Ensure `pyproject.toml` is at repo root (Horizon installs deps from it) |
| Empty hackathons | Lifespan seeds DB; check logs; set writable `HACKSCOUT_DB_PATH` |
| Auth confusion | Horizon free = their OAuth. Self-host = our bearer. Don’t mix configs |

## After Horizon works

1. Note the public URL + how auth works in your client  
2. Decide whether to keep Horizon, or move to Fly for full control + Clerk later  
3. Self-host path remains in [deploy.md](./deploy.md); Clerk plan in [auth-plan.md](./auth-plan.md)

## Cost note

Horizon personal hosting is **free for personal MCP servers**. That’s why it’s a good
first try before paying for always-on Fly/Render compute.
