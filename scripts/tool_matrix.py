#!/usr/bin/env python3
"""Full MCP surface matrix for HackScout.

Runs two layers:
  1) In-process FastMCP Client(server) — protocol-faithful, same handlers as stdio
  2) Real stdio subprocess via `uv run hackscout-mcp` — what Grok/Cursor/Codex/agy spawn

Covers: list/call all tools (28), list/read resources, list/get prompts.
Writes docs/TOOL_MATRIX_REPORT.md
"""
from __future__ import annotations

import asyncio
import json
import os
import sys
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env", override=True)
sys.path.insert(0, str(ROOT))

# Isolate matrix DB from other dogfood DBs unless caller overrides.
os.environ.setdefault(
    "HACKSCOUT_DB_PATH", str(ROOT / "data" / "hackscout_matrix.db")
)
# Matrix prefers deterministic scouts (still exercises MCP tool contracts).
os.environ.setdefault("AGNO_FORCE_DETERMINISTIC", "true")

REPORT: list[str] = []
RESULTS: list[dict[str, Any]] = []


def log(msg: str = "") -> None:
    print(msg, flush=True)
    REPORT.append(msg)


def section(t: str) -> None:
    log(f"\n## {t}\n")


def rec(name: str, ok: bool, detail: str = "", data: Any = None) -> None:
    RESULTS.append({"name": name, "ok": ok, "detail": detail})
    log(f"- **{'PASS' if ok else 'FAIL'}** `{name}` — {detail}")
    if data is not None:
        s = json.dumps(data, indent=2, default=str)
        if len(s) > 1600:
            s = s[:1600] + "\n... (truncated)"
        log(f"\n```json\n{s}\n```\n")


def _content_text(result: Any) -> str:
    parts: list[str] = []
    content = getattr(result, "content", None)
    if content is None and isinstance(result, dict):
        return json.dumps(result)
    for c in content or []:
        parts.append(getattr(c, "text", None) or str(c))
    # structured content (FastMCP may expose .data)
    data = getattr(result, "data", None)
    if data is not None and not parts:
        return json.dumps(data, default=str)
    return "".join(parts)


def _parse(result: Any) -> Any:
    # Prefer structured data when FastMCP returns it (avoids nested "fit" misses).
    data = getattr(result, "data", None)
    if isinstance(data, dict):
        return data
    if data is not None and not isinstance(data, (str, bytes)):
        try:
            return json.loads(json.dumps(data, default=str))
        except Exception:
            pass

    text = _content_text(result).strip()
    if not text:
        return {}
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        start = text.find("{")
        end = text.rfind("}")
        if start >= 0 and end > start:
            try:
                parsed = json.loads(text[start : end + 1])
            except json.JSONDecodeError:
                return {"_raw": text[:500]}
        else:
            return {"_raw": text[:500]}
    # unwrap single nested objects commonly returned by tools
    if isinstance(parsed, dict) and "fit" in parsed and "overall_score" not in parsed:
        fit = parsed.get("fit")
        if isinstance(fit, dict):
            return {**parsed, **fit}
    return parsed


async def call_tool(
    client: Any,
    name: str,
    arguments: dict[str, Any] | None = None,
    *,
    timeout: float = 90.0,
) -> Any:
    try:
        return await asyncio.wait_for(client.call_tool(name, arguments or {}), timeout=timeout)
    except Exception as e:
        # Normalize timeouts so the chain can continue.
        raise TimeoutError(f"{name}: {e}") from e


async def call_tool_soft(
    client: Any,
    name: str,
    arguments: dict[str, Any] | None = None,
    *,
    timeout: float = 90.0,
) -> dict[str, Any]:
    """Call a tool; on timeout/error return a structured dict instead of raising."""
    try:
        return _parse(await call_tool(client, name, arguments, timeout=timeout))
    except Exception as e:
        return {"ok": False, "error": str(e)[:300], "_soft_fail": True}

async def run_tool_chain(client: Any, *, label: str) -> None:
    """Exercise all 28 tools with a coherent state chain."""
    section(f"{label}: tool chain (28 tools)")

    # --- discovery / ingest ---
    d = _parse(
        await call_tool(
            client,
            "discover_hackathon_urls",
            {"query": "AI agents hackathon Devpost 2026", "limit": 5},
        )
    )
    rec(
        f"{label}/discover_hackathon_urls",
        d.get("ok") is not False,
        f"source={d.get('source')} verified={d.get('verified_count')}",
        {"verified_count": d.get("verified_count"), "sample": (d.get("verified_candidates") or [])[:2]},
    )

    live_url = "https://openai.devpost.com/"
    v = _parse(await call_tool(client, "verify_hackathon_url", {"url": live_url}))
    rec(
        f"{label}/verify_hackathon_url",
        bool((v.get("verification") or v).get("ok") if isinstance(v.get("verification"), dict) else v.get("ok")),
        f"status={(v.get('verification') or {}).get('http_status')}",
    )

    ing = _parse(await call_tool(client, "ingest_hackathon_url", {"url": live_url}))
    hid = ing.get("hackathon_id")
    rec(
        f"{label}/ingest_hackathon_url",
        bool(ing.get("ok") and hid),
        f"id={hid} title={ing.get('title')}",
    )
    if not hid:
        # fall back to any live search result
        s0 = _parse(await call_tool(client, "search_hackathons", {"include_demo": False}))
        hs = s0.get("hackathons") or []
        if hs:
            hid = hs[0].get("id")

    s = _parse(
        await call_tool(
            client,
            "search_hackathons",
            {"include_demo": False, "query": "OpenAI", "date_range": "upcoming_and_ongoing"},
        )
    )
    rec(
        f"{label}/search_hackathons",
        "hackathons" in s or "count" in s,
        f"count={s.get('count')} demo_leaks_check=live_only",
    )

    det = _parse(await call_tool(client, "get_hackathon_details", {"hackathon_id": hid or ""}))
    rec(f"{label}/get_hackathon_details", bool(det.get("id") or det.get("ok")), f"id={det.get('id') or hid}")

    tr = _parse(await call_tool(client, "list_tracks", {"hackathon_id": hid or ""}))
    rec(f"{label}/list_tracks", bool(tr.get("ok") or tr.get("tracks")), f"n={len(tr.get('tracks') or [])}")

    rules = _parse(
        await call_tool(
            client,
            "extract_rules_and_requirements",
            {"hackathon_id": hid or "", "refresh_from_web": False},
        )
    )
    rec(f"{label}/extract_rules_and_requirements", bool(rules.get("ok") is not False), f"keys={list(rules)[:8]}")

    # --- project ---
    ap = _parse(
        await call_tool(
            client,
            "analyze_project",
            {
                "repo_url": "https://github.com/Ash-Blanc/hackscout-mcp",
                "pitch_text": (
                    "HackScout is a Developer Tools FastMCP server for agentic "
                    "hackathon intelligence: fit scoring, galleries, scout agents."
                ),
            },
        )
    )
    # analyze may return project dict or wrapped
    pid = ap.get("project_id") or ap.get("id") or (ap.get("profile") or {}).get("id")
    if not pid and ap.get("ok") is not False and ap.get("title"):
        # full project dump
        pid = ap.get("id")
    rec(f"{label}/analyze_project", bool(pid), f"project_id={pid} keys={list(ap)[:10]}")

    if pid:
        der = _parse(await call_tool(client, "derive_project_profile", {"project_id": pid}))
        rec(f"{label}/derive_project_profile", bool(der.get("ok")), f"id={der.get('project_id')}")
    else:
        rec(f"{label}/derive_project_profile", False, "no project_id")

    # --- fit ---
    if pid and hid:
        rank = _parse(
            await call_tool(
                client,
                "rank_best_targets",
                {"project_id": pid, "top_k": 5, "include_demo": False},
            )
        )
        targets = rank.get("targets") or []
        rec(
            f"{label}/rank_best_targets",
            bool(targets or rank.get("ok")),
            f"n={len(targets)} top={(targets[0].get('hackathon_title') if targets else None)}",
        )

        fit = _parse(
            await call_tool(
                client,
                "score_project_fit",
                {"project_id": pid, "hackathon_id": hid},
            )
        )
        score_val = fit.get("overall_score")
        if score_val is None and isinstance(fit.get("fit"), dict):
            score_val = fit["fit"].get("overall_score")
        rec(
            f"{label}/score_project_fit",
            score_val is not None or fit.get("ok") is True,
            f"score={score_val} track={fit.get('track_id') or (fit.get('fit') or {}).get('track_id')}",
        )

        track = _parse(
            await call_tool(
                client,
                "suggest_track_strategy",
                {"project_id": pid, "hackathon_id": hid},
            )
        )
        rec(
            f"{label}/suggest_track_strategy",
            bool(track.get("ok") is not False and track.get("recommended_track")),
            f"track={(track.get('recommended_track') or {}).get('name')} go={track.get('go_no_go')}",
        )
    else:
        for t in ("rank_best_targets", "score_project_fit", "suggest_track_strategy"):
            rec(f"{label}/{t}", False, "missing project_id or hackathon_id")

    # --- winner ---
    pe = _parse(await call_tool(client, "find_past_editions", {"hackathon_id": hid or ""}))
    rec(f"{label}/find_past_editions", pe.get("ok") is not False, f"count={pe.get('count')}")

    lw = _parse(await call_tool(client, "list_winning_submissions", {"hackathon_id": hid or ""}))
    rec(f"{label}/list_winning_submissions", lw.get("ok") is not False, f"count={lw.get('count')}")

    if pid and hid:
        wp = _parse(
            await call_tool(
                client,
                "build_winner_playbook",
                {"project_id": pid, "hackathon_id": hid},
            )
        )
        rec(f"{label}/build_winner_playbook", wp.get("ok") is not False, f"partial={wp.get('partial')}")
    else:
        rec(f"{label}/build_winner_playbook", False, "missing ids")

    # --- gallery / competitors ---
    gal = _parse(
        await call_tool(client, "discover_public_gallery", {"hackathon_id_or_url": hid or live_url})
    )
    rec(
        f"{label}/discover_public_gallery",
        gal.get("ok") is not False,
        f"url={gal.get('public_gallery_url')}",
    )

    ex = await call_tool_soft(
        client,
        "extract_public_submissions",
        {"hackathon_id_or_url": hid or live_url, "page_limit": 1},
        timeout=75.0,
    )
    n_sub = int(ex.get("count") or 0)
    healthy_empty = bool(ex.get("ok") and ex.get("source") == "live_empty" and n_sub == 0)
    rec(
        f"{label}/extract_public_submissions",
        bool(ex.get("ok") and (n_sub > 0 or healthy_empty or ex.get("source"))),
        f"n={n_sub} source={ex.get('source')} healthy_empty={healthy_empty}",
    )

    # Do NOT fan out live TinyFish extracts across every search hit (too slow / hangs).
    # Similarity/crowding tools accept empty galleries with ok/partial payloads.
    competitor_hid = hid

    if pid and competitor_hid:
        cl = await call_tool_soft(
            client,
            "cluster_competitor_projects",
            {"hackathon_id_or_url": competitor_hid},
        )
        # Empty gallery: tool may return ok with zero clusters, or error about no subs.
        cl_ok = (
            cl.get("ok") is True
            or cl.get("clusters") is not None
            or cl.get("cluster_count") is not None
            or "No public" in str(cl.get("error") or "")
            or cl.get("submission_count") == 0
        )
        rec(
            f"{label}/cluster_competitor_projects",
            cl_ok and not cl.get("_soft_fail"),
            f"ok={cl.get('ok')} clusters={cl.get('cluster_count')} subs={cl.get('submission_count')} err={cl.get('error')}",
        )

        sim = _parse(
            await call_tool(
                client,
                "find_similar_submissions",
                {"project_id": pid, "hackathon_id_or_url": competitor_hid, "top_k": 5},
            )
        )
        # ok:false with "no submissions" is acceptable if empty gallery
        rec(
            f"{label}/find_similar_submissions",
            sim.get("ok") is not False or "No public submissions" in str(sim.get("error") or ""),
            f"ok={sim.get('ok')} err={sim.get('error')}",
        )

        crowd = _parse(
            await call_tool(
                client,
                "score_competitor_crowding",
                {"project_id": pid, "hackathon_id_or_url": competitor_hid},
            )
        )
        rec(
            f"{label}/score_competitor_crowding",
            crowd.get("ok") is not False,
            f"crowding={crowd.get('crowding_score') or crowd.get('score')}",
        )

        diffm = _parse(
            await call_tool(
                client,
                "suggest_differentiation_moves",
                {"project_id": pid, "hackathon_id_or_url": competitor_hid},
            )
        )
        rec(
            f"{label}/suggest_differentiation_moves",
            bool(diffm.get("ok") is not False and (diffm.get("differentiation_moves") is not None or diffm.get("ok"))),
            f"moves={len(diffm.get('differentiation_moves') or [])}",
        )
    else:
        for t in (
            "cluster_competitor_projects",
            "find_similar_submissions",
            "score_competitor_crowding",
            "suggest_differentiation_moves",
        ):
            rec(f"{label}/{t}", False, "missing project/hackathon")

    # --- monitoring triad ---
    if hid:
        w = _parse(await call_tool(client, "watch_hackathon", {"hackathon_id": hid}))
        rec(f"{label}/watch_hackathon", bool(w.get("ok")), f"msg={str(w.get('message') or '')[:80]}")

        rf = _parse(await call_tool(client, "refresh_gallery_state", {"hackathon_id": hid}))
        rec(f"{label}/refresh_gallery_state", rf.get("ok") is not False, f"keys={list(rf)[:8]}")

        df = _parse(await call_tool(client, "diff_competitor_landscape", {"hackathon_id": hid}))
        rec(f"{label}/diff_competitor_landscape", df.get("ok") is not False, f"keys={list(df)[:8]}")
    else:
        for t in ("watch_hackathon", "refresh_gallery_state", "diff_competitor_landscape"):
            rec(f"{label}/{t}", False, "no hackathon_id")

    if pid:
        al = _parse(
            await call_tool(client, "alert_submission_opportunity_changes", {"project_id": pid})
        )
        rec(
            f"{label}/alert_submission_opportunity_changes",
            al.get("ok") is not False,
            f"alerts={len(al.get('alerts') or [])}",
        )
    else:
        rec(f"{label}/alert_submission_opportunity_changes", False, "no project_id")

    # --- scout agents ---
    agents = _parse(await call_tool(client, "list_scout_agents", {}))
    rec(
        f"{label}/list_scout_agents",
        bool(agents.get("ok") is not False and (agents.get("agents") or agents.get("count"))),
        f"count={agents.get('count')}",
    )

    run_id = None
    if pid:
        # Prefer deterministic path in matrix for speed/reliability; still exercises
        # the MCP tool contract. Set AGNO_FORCE_DETERMINISTIC=true for stdio child.
        try:
            ra = _parse(
                await call_tool(
                    client,
                    "run_scout_agent",
                    {
                        "agent_id": "fit_strategist",
                        "mode": "quick",
                        "project_id": pid,
                        "hackathon_id": hid,
                        "goal": "Score fit for Developer Tools track",
                    },
                    timeout=60.0,
                )
            )
        except TimeoutError:
            ra = {"ok": False, "error": "run_scout_agent timed out after 60s"}
        run_id = ra.get("run_id")
        rep = ra.get("report") or {}
        rec(
            f"{label}/run_scout_agent",
            bool(ra.get("ok") and run_id),
            f"run_id={run_id} summary_len={len(str(rep.get('executive_summary') or ''))} err={ra.get('error')}",
        )
    else:
        rec(f"{label}/run_scout_agent", False, "no project_id")

    if run_id:
        gs = _parse(await call_tool(client, "get_scout_run", {"run_id": run_id}))
        rec(f"{label}/get_scout_run", bool(gs.get("ok")), f"keys={list(gs)[:10]}")
    else:
        rec(f"{label}/get_scout_run", False, "no run_id")


async def run_resources_prompts(client: Any, *, label: str) -> None:
    section(f"{label}: resources + prompts")

    try:
        resources = await client.list_resources()
        uris = []
        for r in resources:
            uri = str(getattr(r, "uri", None) or r)
            uris.append(uri)
        rec(f"{label}/list_resources", len(uris) >= 1, f"n={len(uris)}", {"uris": uris})

        for uri in uris:
            try:
                # FastMCP client API: read_resource
                content = await client.read_resource(uri)
                text = ""
                if isinstance(content, list):
                    for c in content:
                        text += getattr(c, "text", None) or getattr(c, "blob", None) or str(c)
                else:
                    text = str(content)
                rec(
                    f"{label}/read_resource:{uri}",
                    len(text) > 0,
                    f"bytes={len(text)}",
                )
            except Exception as e:
                rec(f"{label}/read_resource:{uri}", False, str(e)[:200])
    except Exception as e:
        rec(f"{label}/list_resources", False, str(e)[:200])

    try:
        prompts = await client.list_prompts()
        names = [getattr(p, "name", None) or str(p) for p in prompts]
        rec(f"{label}/list_prompts", len(names) >= 1, f"n={len(names)}", {"names": names})

        prompt_args = {
            "project_id": "proj-demo",
            "hackathon_id": "demo",
            "project_summary": "MCP developer tool for hackathon intelligence",
            "hackathon_title": "OpenAI Build Week",
            "sponsor_or_track": "Developer Tools",
            "track_name": "Developer Tools",
            "crowding_notes": "gallery empty early week",
            "winner_patterns": "clear demo + repo",
        }
        for name in names:
            try:
                try:
                    pr = await client.get_prompt(name, prompt_args)
                except TypeError:
                    pr = await client.get_prompt(name)
                except Exception:
                    pr = await client.get_prompt(name, {})
                msgs = getattr(pr, "messages", None) or getattr(pr, "description", None) or pr
                blob = str(msgs)
                rec(f"{label}/get_prompt:{name}", len(blob) > 10, f"len={len(blob)}")
            except Exception as e:
                rec(f"{label}/get_prompt:{name}", False, str(e)[:220])
    except Exception as e:
        rec(f"{label}/list_prompts", False, str(e)[:200])


async def main() -> int:
    t0 = time.time()
    log("# HackScout TOOL MATRIX REPORT\n")
    log(f"- **When (UTC):** {datetime.now(timezone.utc).isoformat()}")
    log(f"- **DB:** `{os.environ.get('HACKSCOUT_DB_PATH')}`")
    log(f"- **Root:** `{ROOT}`\n")

    # ── Layer 1: in-process MCP client ───────────────────────────────────
    section("1. In-process FastMCP Client")
    try:
        from fastmcp import Client
        from app.main import mcp as server

        async with Client(server) as client:
            tools = await client.list_tools()
            tool_names = sorted(t.name for t in tools)
            rec("inproc/list_tools", len(tool_names) == 28, f"n={len(tool_names)}", {"tools": tool_names})
            await run_tool_chain(client, label="inproc")
            await run_resources_prompts(client, label="inproc")
    except Exception as e:
        rec("inproc", False, f"{e}\n{traceback.format_exc()[:800]}")

    # ── Layer 2: real stdio subprocess (what IDEs/CLIs spawn) ────────────
    section("2. Stdio subprocess (`uv run hackscout-mcp`)")
    try:
        from fastmcp import Client
        from fastmcp.client.transports import StdioTransport

        env = os.environ.copy()
        env["HACKSCOUT_DB_PATH"] = os.environ["HACKSCOUT_DB_PATH"]
        env["HACKSCOUT_LOG_LEVEL"] = "WARNING"
        # Fast deterministic scout path for matrix reliability
        env["AGNO_FORCE_DETERMINISTIC"] = "true"
        transport = StdioTransport(
            command="uv",
            args=["run", "--directory", str(ROOT), "hackscout-mcp"],
            env=env,
            cwd=str(ROOT),
        )
        # Per-request timeouts are enforced in call_tool; keep session budget high.
        async with Client(transport, timeout=300) as client:
            tools = await client.list_tools()
            tool_names = sorted(t.name for t in tools)
            rec("stdio/list_tools", len(tool_names) == 28, f"n={len(tool_names)}")
            await run_tool_chain(client, label="stdio")
            await run_resources_prompts(client, label="stdio")
    except Exception as e:
        rec("stdio", False, f"{e}\n{traceback.format_exc()[:1200]}")

    # ── Summary ──────────────────────────────────────────────────────────
    section("Summary")
    passed = sum(1 for r in RESULTS if r["ok"])
    failed = sum(1 for r in RESULTS if not r["ok"])
    fails = [r["name"] for r in RESULTS if not r["ok"]]
    log(f"- **Passed:** {passed}")
    log(f"- **Failed:** {failed}")
    log(f"- **Duration:** {int(time.time() - t0)}s")
    if fails:
        log(f"- **Failures:** {fails}")
    else:
        log("- **Failures:** none")

    # per-layer tool coverage
    for layer in ("inproc", "stdio"):
        layer_tools = [r for r in RESULTS if r["name"].startswith(f"{layer}/") and "/list_" not in r["name"] and "read_resource" not in r["name"] and "get_prompt" not in r["name"]]
        # tool results are layer/toolname
        tool_results = [r for r in RESULTS if r["name"].startswith(f"{layer}/") and r["name"].count("/") == 1]
        ok_t = sum(1 for r in tool_results if r["ok"])
        log(f"- **{layer} tool checks:** {ok_t}/{len(tool_results)} pass")

    out = ROOT / "docs" / "TOOL_MATRIX_REPORT.md"
    out.write_text("\n".join(REPORT) + "\n", encoding="utf-8")
    log(f"\nWrote `{out.relative_to(ROOT)}`")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
