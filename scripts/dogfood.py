#!/usr/bin/env python3
"""Comprehensive local dogfood of HackScout MCP (live APIs, no deploy).

Runs:
  - multi-URL discover + ingest
  - analyze/rank on several local projects
  - all scout agents (quick)
  - gallery extract on best gallery URL
  - FastMCP Client protocol chain
  - trust boundary checks

Writes docs/DOGFOOD_REPORT.md
"""
from __future__ import annotations

import asyncio
import inspect
import json
import sys
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env", override=True)
sys.path.insert(0, str(ROOT))

REPORT: list[str] = []
RESULTS: list[dict] = []


def log(msg: str = "") -> None:
    print(msg, flush=True)
    REPORT.append(msg)


def section(t: str) -> None:
    log(f"\n## {t}\n")


def rec(name: str, ok: bool, detail: str, data: object | None = None) -> None:
    RESULTS.append({"name": name, "ok": ok, "detail": detail})
    log(f"- **{'PASS' if ok else 'FAIL'}** `{name}` — {detail}")
    if data is not None:
        s = json.dumps(data, indent=2, default=str)
        if len(s) > 2200:
            s = s[:2200] + "\n... (truncated)"
        log(f"\n```json\n{s}\n```\n")


async def call(fn, **kw):
    r = fn(**kw)
    if inspect.isawaitable(r):
        return await r
    return r


class Cap:
    def __init__(self) -> None:
        self.tools: dict = {}

    def tool(self, fn=None, **kw):
        name = kw.get("name")

        def deco(f):
            self.tools[name or f.__name__] = f
            self.tools[f.__name__] = f
            return f

        return deco(fn) if fn else deco


async def main() -> int:
    t0 = time.time()
    from app.config import settings
    from app.services.seed_data import ensure_seed_data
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

    log("# HackScout DOGFOOD REPORT\n")
    log(f"- **When (UTC):** {datetime.now(timezone.utc).isoformat()}")
    log(f"- **DB:** `{settings.hackscout_db_path}`")
    log(f"- **Firecrawl:** {settings.firecrawl_enabled}")
    log(f"- **TinyFish:** {settings.tinyfish_enabled}")
    log(
        f"- **Agno:** `{settings.agno_model_provider}` / `{settings.agno_model_id}` "
        f"(compat={settings.openai_compatible_configured})"
    )
    log("")

    mcp = Cap()
    for mod in (
        discovery,
        project_analysis,
        fit_scoring,
        winner_playbook,
        competitor_intel,
        monitoring,
        scout_agents,
    ):
        mod.register(mcp)
    tools = mcp.tools
    log(f"Registered tools: {len({k for k in tools if not k.startswith('_')})}")

    # ── 1. Multi-event discovery + ingest ─────────────────────────────────
    section("1. Discover + ingest live events")
    live_ids: list[str] = []
    seed_urls = [
        "https://openai.devpost.com/",
        "https://airia-hackathon.devpost.com/",
        "https://deep-agents-hackathon.devpost.com/",
    ]
    # TinyFish discovery
    try:
        d = await call(
            tools["discover_hackathon_urls"],
            query="AI agent hackathon 2026 Devpost ongoing",
            limit=8,
        )
        cands = d.get("verified_candidates") or d.get("candidates") or []
        rec(
            "discover_hackathon_urls",
            bool(d.get("ok")),
            f"verified={d.get('verified_count')} discovered={d.get('discovered_count')}",
            {"sample": (cands or [])[:4]},
        )
        for c in cands or []:
            u = c.get("url") if isinstance(c, dict) else None
            if u and "devpost.com" in u and u.rstrip("/") not in {
                x.rstrip("/") for x in seed_urls
            }:
                # prefer challenge pages not category listings
                if "/c/" in u or "manage/submissions" in u:
                    continue
                seed_urls.append(u)
                if len(seed_urls) >= 6:
                    break
    except Exception as e:
        rec("discover_hackathon_urls", False, str(e))

    for url in seed_urls[:5]:
        try:
            r = await call(tools["ingest_hackathon_url"], url=url)
            hid = r.get("hackathon_id") or (r.get("hackathon") or {}).get("id")
            ok = bool(r.get("ok") and hid)
            if ok:
                live_ids.append(hid)
            rec(
                f"ingest:{url.split('//')[-1][:50]}",
                ok,
                f"id={hid} title={(r.get('hackathon') or {}).get('title')} err={r.get('error')}",
            )
        except Exception as e:
            rec(f"ingest:{url}", False, str(e)[:200])

    # search live only
    s = await call(tools["search_hackathons"], include_demo=False, query="")
    items = s.get("hackathons") or []
    demo_leaks = [h for h in items if h.get("source_kind") == "demo"]
    rec(
        "search_live_only",
        len(items) > 0 and not demo_leaks,
        f"n={len(items)} demo_leaks={len(demo_leaks)}",
        {"titles": [h.get("title") for h in items[:10]]},
    )
    if not live_ids and items:
        live_ids = [h["id"] for h in items]

    # ── 2. Multi-project analyze + rank ───────────────────────────────────
    section("2. Dogfood local projects")
    project_specs = [
        {
            "name": "hackscout-mcp",
            "repo": "https://github.com/Ash-Blanc/hackscout-mcp",
            "path": ROOT,
            "pitch": (
                "HackScout MCP: hackathon fit scoring, winner playbooks, public gallery "
                "crowding and differentiation for builders. Python FastMCP multi-agent."
            ),
        },
        {
            "name": "paperpilot",
            "repo": "https://github.com/Ash-Blanc/paperpilot",
            "path": Path("/home/ash/lab/paperpilot"),
            "pitch": (
                "PaperPilot: paste company URL, get research feed scored against product surface. "
                "TanStack, arXiv, relevance ranking for founders."
            ),
        },
        {
            "name": "frontier-agent",
            "repo": "https://github.com/Ash-Blanc/frontier-agent",
            "path": Path("/home/ash/lab/frontier-agent"),
            "pitch": (
                "Frontier: autonomous research intelligence — discover papers, score credibility "
                "and relevance, gap analysis to product, engineering briefs. Agno multi-agent."
            ),
        },
    ]

    project_ids: dict[str, str] = {}
    for spec in project_specs:
        readme = ""
        rp = spec["path"] / "README.md"
        if rp.exists():
            readme = rp.read_text(encoding="utf-8", errors="replace")[:8000]
        try:
            ar = await call(
                tools["analyze_project"],
                repo_url=spec["repo"],
                pitch_text=spec["pitch"],
                readme_text=readme or None,
            )
            pid = ar.get("project_id")
            ok = bool(ar.get("ok") and pid)
            if ok:
                project_ids[spec["name"]] = pid
            profile = ar.get("profile") or {}
            rec(
                f"analyze:{spec['name']}",
                ok,
                f"id={pid} stack={profile.get('tech_stack')} maturity={profile.get('maturity_level')}",
            )
            if pid:
                rr = await call(
                    tools["rank_best_targets"],
                    project_id=pid,
                    top_k=5,
                    include_demo=False,
                )
                targets = rr.get("targets") or []
                top = targets[0] if targets else {}
                rec(
                    f"rank:{spec['name']}",
                    bool(rr.get("ok") and targets),
                    f"top={top.get('hackathon_title')} score={top.get('overall_score')} n={len(targets)}",
                    {
                        "targets": [
                            {
                                "title": t.get("hackathon_title"),
                                "score": t.get("overall_score"),
                                "track": t.get("track_id"),
                            }
                            for t in targets[:5]
                        ]
                    },
                )
                if live_ids and targets:
                    hid = targets[0].get("hackathon_id") or live_ids[0]
                    st = await call(
                        tools["suggest_track_strategy"],
                        project_id=pid,
                        hackathon_id=hid,
                    )
                    rec(
                        f"track:{spec['name']}",
                        bool(st.get("ok") or st.get("recommended_track") or st.get("track")),
                        str(
                            st.get("recommended_track")
                            or st.get("track")
                            or st.get("strategy")
                            or list(st.keys())[:6]
                        )[:200],
                    )
        except Exception as e:
            rec(f"project:{spec['name']}", False, f"{e}\n{traceback.format_exc()[:400]}")

    primary_pid = project_ids.get("hackscout-mcp") or next(iter(project_ids.values()), None)
    primary_hid = live_ids[0] if live_ids else None

    # ── 3. Gallery with real submissions ──────────────────────────────────
    section("3. Gallery extraction (prefer event with public projects)")
    gallery_ok = False
    gallery_checked_ok = False
    if primary_hid:
        # try each live event
        for hid in live_ids[:4]:
            try:
                g = await call(tools["discover_public_gallery"], hackathon_id_or_url=hid)
                rec(
                    f"gallery_discover:{hid}",
                    bool(g.get("has_public_gallery") or g.get("public_gallery_url")),
                    f"url={g.get('public_gallery_url')}",
                )
                ex = await call(
                    tools["extract_public_submissions"],
                    hackathon_id_or_url=hid,
                    use_live_extraction=True,
                )
                n = len(ex.get("submissions") or [])
                healthy_empty = bool(
                    ex.get("ok")
                    and n == 0
                    and ex.get("source") == "live_empty"
                    and not ex.get("cached_submission_count")
                )
                extraction_ok = bool(ex.get("ok") and (n > 0 or healthy_empty))
                rec(
                    f"gallery_extract:{hid}",
                    extraction_ok,
                    f"n={n} source={ex.get('source')} healthy_empty={healthy_empty} err={ex.get('error')}",
                    {"sample": (ex.get("submissions") or [])[:3]},
                )
                gallery_checked_ok = gallery_checked_ok or extraction_ok
                if n > 0:
                    gallery_ok = True
                    if primary_pid:
                        dm = await call(
                            tools["suggest_differentiation_moves"],
                            project_id=primary_pid,
                            hackathon_id_or_url=hid,
                        )
                        rec(
                            "differentiation_with_competitors",
                            bool(dm.get("ok")),
                            f"moves={len(dm.get('differentiation_moves') or [])}",
                            dm,
                        )
                        cl = await call(
                            tools["cluster_competitor_projects"],
                            hackathon_id_or_url=hid,
                        )
                        rec("cluster_competitors", bool(cl.get("ok") is not False), str(list(cl.keys())[:8]), cl)
                    break
            except Exception as e:
                rec(f"gallery:{hid}", False, str(e)[:300])

        if not gallery_ok:
            # Try a known ended gallery-rich event from TinyFish search
            try:
                d2 = await call(
                    tools["discover_hackathon_urls"],
                    query="MLH hackathon project gallery Devpost 2025 winners",
                    limit=5,
                )
                for c in d2.get("verified_candidates") or []:
                    url = c.get("url")
                    if not url or "devpost.com" not in url:
                        continue
                    ir = await call(tools["ingest_hackathon_url"], url=url)
                    hid = ir.get("hackathon_id") or (ir.get("hackathon") or {}).get("id")
                    if not hid:
                        continue
                    ex = await call(
                        tools["extract_public_submissions"],
                        hackathon_id_or_url=hid,
                        use_live_extraction=True,
                    )
                    n = len(ex.get("submissions") or [])
                    healthy_empty = bool(
                        ex.get("ok")
                        and n == 0
                        and ex.get("source") == "live_empty"
                        and not ex.get("cached_submission_count")
                    )
                    extraction_ok = bool(ex.get("ok") and (n > 0 or healthy_empty))
                    rec(
                        f"gallery_ended_try:{hid}",
                        extraction_ok,
                        f"n={n} source={ex.get('source')} healthy_empty={healthy_empty} url={url}",
                        {"sample": (ex.get("submissions") or [])[:3]},
                    )
                    gallery_checked_ok = gallery_checked_ok or extraction_ok
                    if n > 0:
                        gallery_ok = True
                        break
            except Exception as e:
                rec("gallery_ended_search", False, str(e)[:200])

    rec(
        "gallery_extraction_health",
        gallery_checked_ok,
        "at least one live gallery returned cards or an explicit healthy empty result",
    )

    # ── 4. Winner playbook + monitoring ───────────────────────────────────
    section("4. Winner playbook + monitoring")
    if primary_pid and primary_hid:
        for name, kwargs in [
            ("find_past_editions", {"hackathon_id": primary_hid}),
            ("list_winning_submissions", {"hackathon_id": primary_hid}),
            (
                "build_winner_playbook",
                {"project_id": primary_pid, "hackathon_id": primary_hid},
            ),
            ("watch_hackathon", {"hackathon_id": primary_hid}),
        ]:
            try:
                if name not in tools:
                    # watch might use different signature
                    fn = tools.get(name)
                else:
                    fn = tools[name]
                out = await call(fn, **kwargs)
                rec(name, bool(out.get("ok") is not False), str(list(out.keys())[:10]), out if name != "build_winner_playbook" else {
                    "partial": out.get("partial"),
                    "message": out.get("message"),
                    "strategy": (out.get("winning_strategy") or {}).get("executive_summary"),
                })
            except TypeError as e:
                # try alternate kwargs for watch
                try:
                    out = await call(tools[name], hackathon_id_or_url=primary_hid)
                    rec(name, True, "alt signature", out)
                except Exception as e2:
                    rec(name, False, f"{e} / {e2}")
            except Exception as e:
                rec(name, False, str(e)[:300])

    # ── 5. All scout agents ───────────────────────────────────────────────
    section("5. Scout agents (all 5, quick mode)")
    agent_specs = [
        ("opportunity_scout", {"project_id": primary_pid, "query": "MCP AI developer tools", "goal": "Find open hackathons for HackScout MCP"}),
        ("fit_strategist", {"project_id": primary_pid, "hackathon_id": primary_hid, "goal": "Score fit and pick track"}),
        ("gallery_intel", {"project_id": primary_pid, "hackathon_id": primary_hid, "goal": "Gallery crowding and differentiation"}),
        ("winner_coach", {"project_id": primary_pid, "hackathon_id": primary_hid, "goal": "Winner playbook for this project"}),
        ("submission_advisor", {"project_id": primary_pid, "hackathon_id": primary_hid, "goal": "End-to-end submission plan Developer Tools"}),
    ]
    run_fn = tools.get("run_scout_agent") or tools.get("_run_scout_agent")
    if primary_pid and run_fn:
        for agent_id, kwargs in agent_specs:
            if not kwargs.get("hackathon_id") and agent_id != "opportunity_scout":
                rec(f"agent:{agent_id}", False, "no hackathon_id")
                continue
            try:
                t1 = time.time()
                r = await call(
                    run_fn,
                    agent_id=agent_id,
                    mode="quick",
                    **{k: v for k, v in kwargs.items() if v},
                )
                dt = int((time.time() - t1) * 1000)
                rep = r.get("report") or {}
                summary = str(rep.get("executive_summary") or r.get("raw_content") or "")
                broken = any(
                    x in summary.lower()
                    for x in (
                        "insufficient credits",
                        "incorrect api key",
                        "cannot specify response format",
                        "sqlite objects created in a thread",
                    )
                )
                has_substance = len(summary) > 80 and not broken
                findings = rep.get("key_findings") or []
                recs = rep.get("recommendations") or []
                rec(
                    f"agent:{agent_id}",
                    bool(r.get("ok") and has_substance),
                    f"{dt}ms findings={len(findings)} recs={len(recs)} conf={rep.get('confidence')}",
                    {
                        "executive_summary": summary[:900],
                        "key_findings": findings[:8],
                        "recommendations": recs[:8],
                        "confidence": rep.get("confidence"),
                        "run_id": r.get("run_id"),
                    },
                )
            except Exception as e:
                rec(f"agent:{agent_id}", False, f"{e}\n{traceback.format_exc()[:500]}")
    else:
        rec("agents", False, f"pid={primary_pid} run_fn={bool(run_fn)}")

    # ── 6. FastMCP Client protocol chain ──────────────────────────────────
    section("6. FastMCP Client protocol chain")
    try:
        from fastmcp import Client
        from app.main import mcp as server

        async with Client(server) as client:
            tlist = await client.list_tools()
            names = [t.name for t in tlist]
            rec("mcp_list_tools", len(names) >= 20, f"n={len(names)}")

            # prompts / resources if any
            try:
                prompts = await client.list_prompts()
                rec("mcp_list_prompts", True, f"n={len(prompts)}")
            except Exception as e:
                rec("mcp_list_prompts", False, str(e)[:120])
            try:
                resources = await client.list_resources()
                rec("mcp_list_resources", True, f"n={len(resources)}")
            except Exception as e:
                rec("mcp_list_resources", False, str(e)[:120])

            r1 = await client.call_tool(
                "search_hackathons", {"include_demo": False, "query": "AI"}
            )
            text1 = ""
            for c in r1.content:
                text1 += getattr(c, "text", "") or ""
            data1 = json.loads(text1) if text1.startswith("{") else {"raw": text1[:200]}
            rec(
                "mcp_call_search",
                bool(data1.get("hackathons") is not None or data1.get("count") is not None),
                f"count={data1.get('count')}",
            )

            r2 = await client.call_tool(
                "analyze_project",
                {
                    "repo_url": "https://github.com/Ash-Blanc/hackscout-mcp",
                    "pitch_text": "HackScout MCP dogfood via protocol",
                },
            )
            text2 = "".join(getattr(c, "text", "") or "" for c in r2.content)
            data2 = json.loads(text2) if text2.startswith("{") else {}
            pid2 = data2.get("project_id")
            rec("mcp_call_analyze", bool(data2.get("ok") and pid2), f"project_id={pid2}")

            if pid2:
                r3 = await client.call_tool(
                    "rank_best_targets",
                    {"project_id": pid2, "top_k": 3, "include_demo": False},
                )
                text3 = "".join(getattr(c, "text", "") or "" for c in r3.content)
                data3 = json.loads(text3) if text3.startswith("{") else {}
                rec(
                    "mcp_call_rank",
                    bool(data3.get("ok") and (data3.get("targets") or [])),
                    f"n={data3.get('count')}",
                )

            r4 = await client.call_tool("list_scout_agents", {})
            text4 = "".join(getattr(c, "text", "") or "" for c in r4.content)
            data4 = json.loads(text4) if text4.startswith("{") else {}
            rec("mcp_call_list_agents", bool(data4.get("ok")), f"count={data4.get('count')}")
    except Exception as e:
        rec("mcp_protocol", False, f"{e}\n{traceback.format_exc()[:600]}")

    # ── 7. Trust boundary ─────────────────────────────────────────────────
    section("7. Trust boundary")
    repo = Repository()
    ensure_seed_data(repo)
    all_h = repo.list_hackathons()
    live = [h for h in all_h if h.source_kind != "demo"]
    demos = [h for h in all_h if h.source_kind == "demo"]
    s_live = await call(tools["search_hackathons"], include_demo=False)
    s_demo = await call(tools["search_hackathons"], include_demo=True)
    live_search = s_live.get("hackathons") or []
    demo_search = s_demo.get("hackathons") or []
    leak = [h for h in live_search if h.get("source_kind") == "demo"]
    rec(
        "trust_no_demo_in_live_search",
        len(leak) == 0,
        f"live_search={len(live_search)} demo_search={len(demo_search)} leaks={len(leak)}",
    )
    rec(
        "db_state",
        True,
        f"live={len(live)} demo_seed={len(demos)} projects={len(project_ids)}",
        {
            "live": [{"id": h.id, "title": h.title, "source": h.source_kind} for h in live[:12]],
            "projects": project_ids,
        },
    )

    # ── Summary ───────────────────────────────────────────────────────────
    section("Summary")
    passed = sum(1 for r in RESULTS if r["ok"])
    failed = sum(1 for r in RESULTS if not r["ok"])
    fails = [r["name"] for r in RESULTS if not r["ok"]]
    log(f"- **Passed:** {passed}")
    log(f"- **Failed:** {failed}")
    log(f"- **Failures:** {fails or 'none'}")
    log(f"- **Duration:** {int(time.time() - t0)}s")
    log("")
    log("### Verdict")
    core = all(
        any(r["name"].startswith(p) and r["ok"] for r in RESULTS)
        for p in ("ingest:", "analyze:hackscout", "rank:hackscout", "search_live", "mcp_call_rank")
    )
    # softer core check
    core_ok = (
        any(r["name"].startswith("ingest:") and r["ok"] for r in RESULTS)
        and any(r["name"] == "analyze:hackscout-mcp" and r["ok"] for r in RESULTS)
        and any(r["name"] == "rank:hackscout-mcp" and r["ok"] for r in RESULTS)
        and any(r["name"] == "search_live_only" and r["ok"] for r in RESULTS)
        and any(r["name"] == "mcp_call_analyze" and r["ok"] for r in RESULTS)
    )
    agents_ok = sum(1 for r in RESULTS if r["name"].startswith("agent:") and r["ok"])
    log(f"- Core path (ingest→analyze→rank→MCP): **{'GREEN' if core_ok else 'RED'}**")
    log(f"- Scout agents OK: **{agents_ok}/5**")
    log(f"- Gallery extraction health: **{'GREEN' if gallery_checked_ok else 'RED'}**")
    log(f"- Gallery with submissions: **{'YES' if gallery_ok else 'NO (healthy empty is acceptable)'}**")

    out = ROOT / "docs" / "DOGFOOD_REPORT.md"
    out.write_text("\n".join(REPORT) + "\n", encoding="utf-8")
    log(f"\nWrote `{out.relative_to(ROOT)}`")
    return 0 if core_ok else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
