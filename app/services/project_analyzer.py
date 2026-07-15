from __future__ import annotations

import hashlib
import re
from typing import Any
from urllib.parse import urlparse

import httpx

from app.models.project import ProjectProfile

STACK_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("python", re.compile(r"\bpython\b|pyproject\.toml|\.py\b", re.I)),
    ("typescript", re.compile(r"\btypescript\b|\.tsx?\b", re.I)),
    ("javascript", re.compile(r"\bjavascript\b|package\.json", re.I)),
    ("react", re.compile(r"\breact\b", re.I)),
    ("next.js", re.compile(r"\bnext\.?js\b", re.I)),
    ("fastapi", re.compile(r"\bfastapi\b", re.I)),
    ("fastmcp", re.compile(r"\bfastmcp\b|\bmcp\b", re.I)),
    ("langchain", re.compile(r"\blangchain\b", re.I)),
    ("openai", re.compile(r"\bopenai\b", re.I)),
    ("anthropic", re.compile(r"\banthropic\b|\bclaude\b", re.I)),
    ("solidity", re.compile(r"\bsolidity\b|\.sol\b", re.I)),
    ("rust", re.compile(r"\brust\b|cargo\.toml", re.I)),
    ("go", re.compile(r"\bgolang\b|\bgo mod\b", re.I)),
    ("docker", re.compile(r"\bdocker\b|dockerfile", re.I)),
    ("postgres", re.compile(r"\bpostgres(?:ql)?\b", re.I)),
    ("sqlite", re.compile(r"\bsqlite\b", re.I)),
    ("rag", re.compile(r"\brag\b|retrieval.augmented", re.I)),
    ("agents", re.compile(r"\bagents?\b|tool.?use", re.I)),
]

NOVELTY_HINTS = [
    "mcp",
    "agent",
    "hackathon",
    "fit score",
    "competitor",
    "differentiation",
    "gallery",
    "embedding",
    "novelty",
    "sponsor track",
]


def make_project_id(
    repo_url: str | None,
    demo_url: str | None,
    pitch_text: str | None,
) -> str:
    basis = (repo_url or "") + "|" + (demo_url or "") + "|" + (pitch_text or "")[:200]
    digest = hashlib.sha1(basis.encode("utf-8")).hexdigest()[:12]
    return f"proj-{digest}"


async def fetch_github_readme(repo_url: str) -> str:
    parsed = urlparse(repo_url)
    parts = [p for p in parsed.path.split("/") if p]
    if len(parts) < 2:
        return ""
    owner, repo = parts[0], parts[1].removesuffix(".git")
    raw_urls = [
        f"https://raw.githubusercontent.com/{owner}/{repo}/main/README.md",
        f"https://raw.githubusercontent.com/{owner}/{repo}/master/README.md",
    ]
    async with httpx.AsyncClient(timeout=20.0, follow_redirects=True) as client:
        for url in raw_urls:
            try:
                resp = await client.get(url)
                if resp.status_code == 200 and resp.text.strip():
                    return resp.text[:20000]
            except httpx.HTTPError:
                continue
    return ""


def extract_stack(text: str) -> list[str]:
    found: list[str] = []
    for name, pattern in STACK_PATTERNS:
        if pattern.search(text) and name not in found:
            found.append(name)
    return found


def extract_model_usage(text: str) -> list[str]:
    models: list[str] = []
    patterns = [
        ("gpt-4", r"\bgpt-?4\b"),
        ("gpt-5", r"\bgpt-?5\b"),
        ("claude", r"\bclaude\b"),
        ("gemini", r"\bgemini\b"),
        ("llama", r"\bllama\b"),
        ("embeddings", r"\bembedding"),
        ("whisper", r"\bwhisper\b"),
    ]
    for name, pat in patterns:
        if re.search(pat, text, re.I):
            models.append(name)
    return models


def infer_maturity(text: str, has_demo: bool, has_repo: bool) -> tuple[str, float]:
    lower = text.lower()
    artifacts = 0
    if has_demo:
        artifacts += 1
    if has_repo:
        artifacts += 1
    if "mvp" in lower or "production" in lower:
        return "mvp", min(1.0, 0.7 + 0.1 * artifacts)
    if "prototype" in lower or "poc" in lower:
        return "prototype", min(1.0, 0.5 + 0.15 * artifacts)
    if has_demo and has_repo:
        return "mvp", 0.75
    if has_demo:
        return "prototype", 0.6
    if has_repo:
        return "prototype", 0.55
    if len(text) > 400:
        return "prototype", 0.45
    return "idea", 0.3


def infer_problem_space(text: str) -> str:
    lower = text.lower()
    mapping = [
        ("hackathon", "hackathon discovery and competitive positioning"),
        ("climate", "climate and sustainability"),
        ("energy", "energy optimization"),
        ("defi", "decentralized finance"),
        ("web3", "web3 and onchain applications"),
        ("support", "customer support automation"),
        ("developer", "developer productivity"),
        ("agent", "AI agents and tool use"),
        ("rag", "knowledge retrieval and RAG apps"),
    ]
    for key, label in mapping:
        if key in lower:
            return label
    return "general software product"


def derive_profile_fields(project: ProjectProfile) -> ProjectProfile:
    blob = "\n".join(
        [
            project.title,
            project.summary,
            project.pitch_text,
            project.readme_text,
        ]
    )
    stack = extract_stack(blob)
    models = extract_model_usage(blob)
    novelty = [h for h in NOVELTY_HINTS if h in blob.lower()]
    maturity, readiness = infer_maturity(
        blob, bool(project.demo_url), bool(project.repo_url)
    )
    artifacts: list[str] = []
    if project.repo_url:
        artifacts.append("github repo")
    if project.demo_url:
        artifacts.append("live demo")
    if "video" in blob.lower() or "youtube" in blob.lower():
        artifacts.append("demo video")
    if project.readme_text or project.pitch_text:
        artifacts.append("write-up")

    title = project.title
    if not title:
        if project.repo_url:
            title = urlparse(project.repo_url).path.rstrip("/").split("/")[-1]
        else:
            # Prefer a leading ProperName / ProductName from pitch
            m = re.match(
                r"^([A-Z][A-Za-z0-9]+(?:\s*[A-Z][A-Za-z0-9]+)*)\b",
                (project.pitch_text or project.readme_text or "").strip(),
            )
            title = m.group(1) if m else "Untitled Project"

    summary = project.summary
    if not summary:
        source = project.pitch_text or project.readme_text
        summary = _first_paragraph(source)[:500]

    project.title = title
    project.summary = summary
    project.problem_space = project.problem_space or infer_problem_space(blob)
    project.tech_stack = sorted(set(project.tech_stack) | set(stack))
    project.model_usage = sorted(set(project.model_usage) | set(models))
    project.novelty_tags = sorted(set(project.novelty_tags) | set(novelty))
    project.maturity_level = (
        project.maturity_level if project.maturity_level != "unknown" else maturity
    )
    project.demo_readiness = max(project.demo_readiness, readiness)
    project.artifacts_available = sorted(set(project.artifacts_available) | set(artifacts))
    if not project.target_users:
        project.target_users = _infer_users(blob)
    return project


async def analyze_project_inputs(
    repo_url: str | None = None,
    demo_url: str | None = None,
    pitch_text: str | None = None,
    readme_text: str | None = None,
) -> ProjectProfile:
    if not any([repo_url, demo_url, pitch_text, readme_text]):
        raise ValueError(
            "Provide at least one of repo_url, demo_url, pitch_text, or readme_text"
        )

    readme = readme_text or ""
    if repo_url and not readme:
        readme = await fetch_github_readme(repo_url)

    project = ProjectProfile(
        id=make_project_id(repo_url, demo_url, pitch_text),
        repo_url=repo_url,
        demo_url=demo_url,
        pitch_text=pitch_text or "",
        readme_text=readme,
    )
    return derive_profile_fields(project)


def profile_to_dict(project: ProjectProfile) -> dict[str, Any]:
    return project.model_dump(mode="json")


def _first_paragraph(text: str) -> str:
    if not text:
        return ""
    # Skip markdown titles
    lines = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or stripped.startswith("!["):
            if lines:
                break
            continue
        lines.append(stripped)
        if len(" ".join(lines)) > 280:
            break
    return " ".join(lines)


def _infer_users(text: str) -> list[str]:
    lower = text.lower()
    users: list[str] = []
    if "developer" in lower or "builder" in lower or "hackathon" in lower:
        users.append("hackathon builders")
    if "student" in lower:
        users.append("students")
    if "startup" in lower or "founder" in lower:
        users.append("startup founders")
    if not users:
        users.append("software builders")
    return users
