#!/usr/bin/env python3
"""LOCAL live smoke for HackScout MCP tools (stdio-equivalent, real APIs).

No remote deploy. No seed/demo fixtures treated as live data.
Writes docs/LIVE_SMOKE.md and exits 0 when the core local path is green.
"""
from __future__ import annotations

import asyncio
import inspect
import json
import sys
import traceback
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
sys.path.insert(0, str(ROOT))

REPORT: list[str] = []
RESULTS: dict[str, dict] = {}


def log(msg: str = "") -> None:
    print(msg, flush=True)
    REPORT.append(msg)


def section(title: str) -> None:
    log(f"\n## {title}\n")


def record(name: str, ok: bool, detail: str, data: object | None = None) -> None:
    RESULTS[name] = {"ok": ok, "detail": detail}
    status = "PASS" if ok else "FAIL"
    log(f"- **{status}** `{name}` — {detail}")
    if data is not None:
        snippet = json.dumps(data, indent=2, default=str)
        if len(snippet) > 2500:
            snippet = snippet[:2500] + "\n... (truncated)"
        log(f"\n```json\n{snippet}\n```\n")


async def call(fn, **kwargs):
    """Call a tool that may be sync or async."""
    # Prefer MCP-registered name via __name__ / attributes
    res = fn(**kwargs)
    if inspect.isawaitable(res):
        return await res
    return res


class CaptureMCP:
    """Minimal FastMCP-like registrar that keeps callables by public tool name."""

    def __init__(self) -> None:
        self.tools: dict[str, object] = {}

    def tool(self, fn=None, **kwargs):
        name = kwargs.get("name")

        def deco(f):
            tool_name = name or f.__name__
            # strip leading underscore from private wrappers only if no explicit name
            if tool_name.startswith("_") and not name:
                tool_name = tool_name.lstrip("_")
            self.tools[tool_name] = f
            # also index by function name for convenience
            self.tools[f.__name__] = f
            return f

        if fn is not None:
            return deco(fn)
        return deco


async def main() -> int:
    from app.config import settings
    from app.services.firecrawl_client import FirecrawlClient
    from app.services.tinyfish_client import TinyFishClient
    from app.storage.repositories import Repository
    from app.tools import (
        competitor_intel,
        discovery,
        fit_scoring,
        monitoring,
        project_analysis,
        scout_agents,
        winner_playbook,
    )

    log("# HackScout LOCAL LIVE_SMOKE\n")
    log(f"- **When (UTC):** {datetime.now(timezone.utc).isoformat()}")
    log(f"- **Mode:** local in-process tool calls (same code path as MCP stdio)")
    log(f"- **DB:** `{settings.hackscout_db_path}`")
    log(f"- **Firecrawl:** {'ON' if settings.firecrawl_enabled else 'OFF'}")
    log(f"- **TinyFish:** {'ON' if settings.tinyfish_enabled else 'OFF'}")
    log(
        f"- **Agno:** `{settings.agno_model_provider}` / `{settings.agno_model_id}` "
        f"(openrouter={'yes' if settings.openrouter_configured else 'no'})"
    )
    log("")
    log("> `include_demo=False` everywhere. Demo seed rows may exist in DB but must not appear in live search.")

    section("0. Live API probes")
    tf = TinyFishClient()
    try:
        s = await tf.search("OpenAI Build Week Devpost 2026", limit=3)
        record(
            "tinyfish_search",
            bool(s.get("ok") and s.get("results")),
            f"n={len(s.get('results') or [])} err={s.get('error')}",
            {"results": (s.get("results") or [])[:3]},
        )
    except Exception as e:
        record("tinyfish_search", False, str(e))

    fc = FirecrawlClient()
    try:
        scraped = await fc.scrape("https://openai.devpost.com/")
        record(
            "firecrawl_scrape",
            bool(scraped.get("ok") and (scraped.get("markdown") or scraped.get("metadata"))),
            f"md_len={len(scraped.get('markdown') or '')} title={(scraped.get('metadata') or {}).get('title')}",
        )
    except Exception as e:
        record("firecrawl_scrape", False, str(e))

    try:
        ex = await fc.extract_hackathon("https://openai.devpost.com/")
        record(
            "firecrawl_extract_hackathon",
            bool(ex.get("ok") and (ex.get("extracted") or {}).get("title")),
            f"title={(ex.get('extracted') or {}).get('title')!r} err={ex.get('error')}",
            ex.get("extracted"),
        )
    except Exception as e:
        record("firecrawl_extract_hackathon", False, f"{e}\n{traceback.format_exc()}")

    # Register ALL tool modules
    mcp = CaptureMCP()
    discovery.register(mcp)
    project_analysis.register(mcp)
    fit_scoring.register(mcp)
    winner_playbook.register(mcp)
    competitor_intel.register(mcp)
    monitoring.register(mcp)
    scout_agents.register(mcp)
    tools = mcp.tools
    unique = sorted({k for k in tools if not k.startswith("_")})
    log(f"\nRegistered tool names ({len(unique)}): {unique}\n")

    LIVE_URL = "https://openai.devpost.com/"

    section("1. verify_hackathon_url")
    try:
        v = await call(tools["verify_hackathon_url"], url=LIVE_URL)
        record("verify_hackathon_url", bool(v.get("ok")), f"status={v.get('verification', {}).get('http_status')}", v)
    except Exception as e:
        record("verify_hackathon_url", False, f"{e}\n{traceback.format_exc()}")

    section("2. ingest_hackathon_url (live Firecrawl → store)")
    live_hid = None
    try:
        r = await call(tools["ingest_hackathon_url"], url=LIVE_URL)
        live_hid = (
            r.get("hackathon_id")
            or (r.get("hackathon") or {}).get("id")
        )
        record(
            "ingest_hackathon_url",
            bool(r.get("ok") and live_hid),
            f"hackathon_id={live_hid} err={r.get('error')}",
            {
                "ok": r.get("ok"),
                "error": r.get("error"),
                "hackathon_id": live_hid,
                "title": (r.get("hackathon") or {}).get("title"),
                "status": (r.get("hackathon") or {}).get("status"),
                "source_kind": (r.get("hackathon") or {}).get("source_kind"),
                "tracks": (r.get("hackathon") or {}).get("tracks"),
            },
        )
        if r.get("hackathon"):
            log(f"  title={r['hackathon'].get('title')} status={r['hackathon'].get('status')}")
    except Exception as e:
        record("ingest_hackathon_url", False, f"{e}\n{traceback.format_exc()}")

    # second live URL for diversity
    section("2b. discover_hackathon_urls + ingest a TinyFish candidate")
    try:
        d = await call(tools["discover_hackathon_urls"], query="AI agents hackathon 2026 Devpost", limit=5)
        cands = d.get("candidates") or d.get("results") or d.get("urls") or []
        record(
            "discover_hackathon_urls",
            bool(d.get("ok") is not False and cands is not None),
            f"n={len(cands) if isinstance(cands, list) else 'n/a'}",
            d if not isinstance(cands, list) or len(cands) <= 5 else {"count": len(cands), "sample": cands[:5]},
        )
        # try ingest first verified-looking URL that isn't openai already
        if isinstance(cands, list):
            for c in cands:
                url = c.get("url") if isinstance(c, dict) else str(c)
                if not url or "openai.devpost" in url:
                    continue
                ir = await call(tools["ingest_hackathon_url"], url=url)
                if ir.get("ok"):
                    record("ingest_second_event", True, f"{url} → {ir.get('hackathon_id')}", ir.get("hackathon"))
                    break
            else:
                record("ingest_second_event", False, "no secondary candidate ingested (ok if only one live)")
    except Exception as e:
        record("discover_hackathon_urls", False, f"{e}\n{traceback.format_exc()}")

    section("3. search_hackathons (include_demo=False)")
    try:
        s = await call(
            tools["search_hackathons"],
            query="",
            include_demo=False,
            date_range="upcoming_and_ongoing",
        )
        items = s.get("hackathons") or s.get("results") or s.get("items") or []
        demo_leaks = [h for h in items if isinstance(h, dict) and h.get("source_kind") == "demo"]
        ok = isinstance(items, list) and len(demo_leaks) == 0 and (len(items) > 0 or not live_hid)
        if live_hid and len(items) == 0:
            ok = False
        record(
            "search_hackathons_live_only",
            ok,
            f"n={len(items)} demo_leaks={len(demo_leaks)}",
            {"sample": items[:5], "trust_policy": s.get("trust_policy"), "filters": s.get("filters")},
        )
        if items and not live_hid:
            live_hid = items[0].get("id") or items[0].get("hackathon_id")
    except Exception as e:
        record("search_hackathons_live_only", False, f"{e}\n{traceback.format_exc()}")
        items = []

    section("4. analyze_project (this repo)")
    project_id = None
    try:
        readme = (ROOT / "README.md").read_text(encoding="utf-8")[:8000]
        ar = await call(
            tools["analyze_project"],
            repo_url="https://github.com/Ash-Blanc/hackscout-mcp",
            pitch_text=(
                "HackScout MCP helps builders pick hackathons, tracks, and differentiation "
                "using fit scores, winner playbooks, and public gallery intel. Python + FastMCP."
            ),
            readme_text=readme,
        )
        project_id = ar.get("project_id")
        record("analyze_project", bool(ar.get("ok") and project_id), f"project_id={project_id}", ar.get("profile"))
    except Exception as e:
        record("analyze_project", False, f"{e}\n{traceback.format_exc()}")

    section("5. rank_best_targets + score + track strategy")
    top_h = live_hid
    if project_id:
        try:
            rr = await call(tools["rank_best_targets"], project_id=project_id, top_k=5, include_demo=False)
            targets = rr.get("targets") or []
            if targets:
                top_h = targets[0].get("hackathon_id") or top_h
            record(
                "rank_best_targets",
                bool(rr.get("ok") and len(targets) > 0),
                f"count={rr.get('count')} top={targets[0].get('hackathon_title') if targets else None}",
                {"targets": targets[:5], "trust_policy": rr.get("trust_policy")},
            )
        except Exception as e:
            record("rank_best_targets", False, str(e))

        if top_h:
            try:
                sf = await call(tools["score_project_fit"], project_id=project_id, hackathon_id=top_h)
                record("score_project_fit", bool(sf.get("ok")), f"hackathon={top_h}", sf.get("fit"))
            except Exception as e:
                record("score_project_fit", False, str(e))
            try:
                st = await call(tools["suggest_track_strategy"], project_id=project_id, hackathon_id=top_h)
                record(
                    "suggest_track_strategy",
                    bool(st.get("ok") or st.get("recommended_track") or st.get("track")),
                    "ok",
                    st,
                )
            except Exception as e:
                record("suggest_track_strategy", False, str(e))
            try:
                det = await call(tools["get_hackathon_details"], hackathon_id=top_h)
                record("get_hackathon_details", bool(det.get("ok")), top_h, det.get("hackathon"))
            except Exception as e:
                record("get_hackathon_details", False, str(e))
            try:
                tr = await call(tools["list_tracks"], hackathon_id=top_h)
                record("list_tracks", bool(tr.get("ok")), f"n={len(tr.get('tracks') or [])}", tr)
            except Exception as e:
                record("list_tracks", False, str(e))
            try:
                rules = await call(
                    tools["extract_rules_and_requirements"],
                    hackathon_id=top_h,
                    refresh_from_web=True,
                )
                record("extract_rules_and_requirements", bool(rules.get("ok")), "refresh_from_web=True", rules)
            except Exception as e:
                record("extract_rules_and_requirements", False, str(e))
    else:
        record("rank_best_targets", False, "no project_id")

    section("6. winner playbook")
    if project_id and top_h:
        try:
            pe = await call(tools["find_past_editions"], hackathon_id=top_h)
            record("find_past_editions", True, f"keys={list(pe.keys())}", pe)
        except Exception as e:
            record("find_past_editions", False, str(e))
        try:
            lw = await call(tools["list_winning_submissions"], hackathon_id=top_h)
            record("list_winning_submissions", True, f"ok={lw.get('ok')}", lw)
        except Exception as e:
            record("list_winning_submissions", False, str(e))
        try:
            wp = await call(tools["build_winner_playbook"], project_id=project_id, hackathon_id=top_h)
            record(
                "build_winner_playbook",
                bool(wp.get("ok") or "playbook" in wp or "patterns" in wp),
                "ok",
                wp,
            )
        except Exception as e:
            record("build_winner_playbook", False, str(e))
    else:
        record("build_winner_playbook", False, "skipped")

    section("7. gallery / competitor intel (live TinyFish when possible)")
    if top_h:
        try:
            g = await call(tools["discover_public_gallery"], hackathon_id_or_url=top_h)
            record("discover_public_gallery", bool(g.get("ok") is not False), str(g.get("gallery_url") or g.get("error")), g)
        except Exception as e:
            record("discover_public_gallery", False, str(e))
        try:
            exs = await call(
                tools["extract_public_submissions"],
                hackathon_id_or_url=top_h,
                use_live_extraction=True,
            )
            # honest failure is acceptable; silent fake data is not
            honest = exs.get("ok") is False and bool(exs.get("error") or exs.get("reason"))
            ok = bool(exs.get("ok")) or honest
            n = len(exs.get("submissions") or exs.get("items") or [])
            record(
                "extract_public_submissions",
                ok,
                f"ok={exs.get('ok')} n={n} err={exs.get('error') or exs.get('reason')}",
                exs,
            )
        except Exception as e:
            record("extract_public_submissions", False, f"{e}\n{traceback.format_exc()}")
        if project_id:
            try:
                dm = await call(
                    tools["suggest_differentiation_moves"],
                    project_id=project_id,
                    hackathon_id_or_url=top_h,
                )
                record("suggest_differentiation_moves", bool(dm.get("ok") or dm.get("moves")), "ok", dm)
            except Exception as e:
                record("suggest_differentiation_moves", False, str(e))
    else:
        record("discover_public_gallery", False, "no hackathon_id")

    section("8. scout agents (local)")
    try:
        ls = await call(tools["list_scout_agents"])
        record("list_scout_agents", bool(ls.get("ok")), f"count={ls.get('count')} agno={ls.get('engine')}", ls.get("engine"))
    except Exception as e:
        record("list_scout_agents", False, str(e))

    run_fn = tools.get("run_scout_agent") or tools.get("_run_scout_agent")
    if project_id and run_fn:
        try:
            run = await call(
                run_fn,
                agent_id="opportunity_scout",
                mode="quick",
                project_id=project_id,
                query="AI MCP developer tools hackathons",
                goal="Find open/upcoming hackathons fit for an MCP hackathon-intel product",
            )
            record(
                "run_scout_agent_opportunity_scout_quick",
                bool(run.get("ok") or run.get("run_id") or run.get("report")),
                f"run_id={run.get('run_id')} status={run.get('status')}",
                run,
            )
        except Exception as e:
            record("run_scout_agent_opportunity_scout_quick", False, f"{e}\n{traceback.format_exc()}")

        if top_h:
            try:
                run2 = await call(
                    run_fn,
                    agent_id="submission_advisor",
                    mode="quick",
                    project_id=project_id,
                    hackathon_id=top_h,
                    goal="Plan submission strategy for OpenAI Build Week / best fit events",
                )
                record(
                    "run_scout_agent_submission_advisor_quick",
                    bool(run2.get("ok") or run2.get("run_id") or run2.get("report")),
                    f"run_id={run2.get('run_id')} status={run2.get('status')}",
                    run2,
                )
            except Exception as e:
                record(
                    "run_scout_agent_submission_advisor_quick",
                    False,
                    f"{e}\n{traceback.format_exc()}",
                )
    else:
        record("run_scout_agent", False, f"run_fn={bool(run_fn)} project_id={project_id}")

    section("9. trust boundary inventory")
    repo = Repository()
    all_h = repo.list_hackathons()
    live = [h for h in all_h if h.source_kind != "demo"]
    demos = [h for h in all_h if h.source_kind == "demo"]
    record(
        "db_inventory",
        True,
        f"live={len(live)} demo_seed={len(demos)}",
        {
            "live": [{"id": h.id, "title": h.title, "source": h.source_kind, "status": h.status} for h in live[:15]],
            "demo_sample": [h.title for h in demos[:5]],
        },
    )

    section("Summary")
    passed = sum(1 for r in RESULTS.values() if r["ok"])
    failed = sum(1 for r in RESULTS.values() if not r["ok"])
    critical = [
        "firecrawl_extract_hackathon",
        "ingest_hackathon_url",
        "analyze_project",
        "search_hackathons_live_only",
        "rank_best_targets",
    ]
    crit_fail = [c for c in critical if c in RESULTS and not RESULTS[c]["ok"]]
    log(f"- Passed: **{passed}**")
    log(f"- Failed: **{failed}**")
    log(f"- Critical failures: {crit_fail or 'none'}")
    log("")
    log("### Core local path")
    log("1. Live scrape/extract → ingest real event")
    log("2. analyze_project on real repo")
    log("3. rank_best_targets with include_demo=False returning that event")
    log("4. Optional: gallery + scout agent")

    out = ROOT / "docs" / "LIVE_SMOKE.md"
    out.write_text("\n".join(REPORT) + "\n", encoding="utf-8")
    log(f"\nWrote `{out.relative_to(ROOT)}`")

    core_ok = not crit_fail
    return 0 if core_ok else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
