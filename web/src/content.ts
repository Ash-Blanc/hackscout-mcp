import type { ReactNode } from "react";

/* Real HackScout content, lifted from README.md / docs/tools.md.
   Landing copy stays short — depth lives in /docs. */

export const AGENTS: {
  id: string;
  role: string;
  blurb: string;
  mode?: string;
}[] = [
  {
    id: "opportunity_scout",
    role: "Discover & filter",
    blurb: "Live and upcoming events, normalized.",
  },
  {
    id: "fit_strategist",
    role: "Fit score + go/no-go",
    blurb: "Dimension breakdown and best track.",
  },
  {
    id: "gallery_intel",
    role: "Crowding & differentiation",
    blurb: "Nearest neighbors and positioning moves.",
  },
  {
    id: "winner_coach",
    role: "Past-winner playbook",
    blurb: "Patterns from prior editions, mapped to you.",
  },
  {
    id: "submission_advisor",
    role: "End-to-end orchestrator",
    blurb: "Full loop in one oracle run.",
    mode: "oracle",
  },
];

export const CAPABILITIES: {
  tag: string;
  title: string;
  body: string;
}[] = [
  {
    tag: "Discovery",
    title: "Find the right event",
    body: "Search by stack, mode, geography, and prizes — rules and tracks normalized.",
  },
  {
    tag: "Fit",
    title: "Explainable fit scores",
    body: "Six transparent dimensions with a written rationale you can defend.",
  },
  {
    tag: "Winners",
    title: "Winner playbooks",
    body: "What actually won before, mapped onto your current build.",
  },
  {
    tag: "Intel",
    title: "Public gallery intel",
    body: "Crowding risk and concrete differentiation moves. Public data only.",
  },
];

export const FLOW: {
  step: string;
  title: string;
  detail: string;
  tool: string;
}[] = [
  {
    step: "01",
    title: "Profile the build",
    detail: "Structured project profile from repo, demo, or pitch.",
    tool: "analyze_project",
  },
  {
    step: "02",
    title: "Rank the targets",
    detail: "Top hackathons with score breakdowns.",
    tool: "rank_best_targets",
  },
  {
    step: "03",
    title: "Pick the track",
    detail: "Best track, sponsor challenge, positioning.",
    tool: "suggest_track_strategy",
  },
  {
    step: "04",
    title: "Study the winners",
    detail: "Past-edition patterns mapped to you.",
    tool: "build_winner_playbook",
  },
  {
    step: "05",
    title: "Beat the crowd",
    detail: "Neighbors, crowding, differentiation.",
    tool: "suggest_differentiation_moves",
  },
];

export const NAV: { label: string; href: string }[] = [
  { label: "Capabilities", href: "#capabilities" },
  { label: "Agents", href: "#agents" },
  { label: "Workflow", href: "#workflow" },
  { label: "Install", href: "#install" },
  { label: "Docs", href: "/docs" },
];

export const INSTALL_STEPS: { label: string; code: string }[] = [
  {
    label: "Copy your endpoint",
    code: `# Available in your HackScout workspace
HACKSCOUT_MCP_URL="<your-workspace-endpoint>"`,
  },
  {
    label: "Add to your MCP client",
    code: `{
  "mcpServers": {
    "hackscout": {
      "url": "<your-workspace-endpoint>"
    }
  }
}`,
  },
];

export const FOOTER_LINKS: { title: string; links: { label: string; href: string }[] }[] = [
  {
    title: "Product",
    links: [
      { label: "Capabilities", href: "#capabilities" },
      { label: "Agents", href: "#agents" },
      { label: "Workflow", href: "#workflow" },
      { label: "Install", href: "#install" },
    ],
  },
  {
    title: "Docs",
    links: [
      { label: "Usage", href: "/docs#usage" },
      { label: "Tools", href: "/docs#tools" },
      { label: "Connection", href: "/docs#connection" },
    ],
  },
  {
    title: "Workspace",
    links: [
      { label: "Get the server", href: "/auth?mode=signup" },
      { label: "Dashboard", href: "/dashboard" },
    ],
  },
];

export const Noop: ReactNode = null;
