import { useUser } from "@clerk/react";
import { FormEvent, useMemo, useState } from "react";
import { PortalNav } from "../components/PortalNav";
import { useClerkEnabled } from "../lib/clerk";

const FOCUS_OPTIONS = [
  { value: "best-fit", label: "Best-fit hackathons" },
  { value: "track", label: "Which track to target" },
  { value: "differentiate", label: "How to differentiate" },
  { value: "oracle", label: "Full oracle loop" },
] as const;

const MENU = [
  { id: "overview", label: "Overview", href: "/dashboard", icon: "⌁" },
  { id: "projects", label: "My projects", href: "#projects", icon: "□" },
  { id: "targets", label: "Saved targets", href: "#targets", icon: "↗" },
  { id: "runs", label: "Scout runs", href: "#runs", icon: "◈" },
] as const;

const RECENT_RUNS = [
  {
    title: "Submission advisor",
    detail: "End-to-end positioning loop",
    mode: "oracle",
    ready: true,
    meta: "Ready when you are",
  },
  {
    title: "Winner playbook",
    detail: "Past editions mapped to your build",
    mode: "deep",
    ready: false,
    meta: "No run yet",
  },
  {
    title: "Gallery intel",
    detail: "Crowding + differentiation moves",
    mode: "quick",
    ready: false,
    meta: "No run yet",
  },
];

export function DashboardPage() {
  const clerkEnabled = useClerkEnabled();

  if (!clerkEnabled) {
    return <DashboardStatus title="Workspace access needs configuration." detail="Add the Clerk publishable key before opening the dashboard." action="Configure Clerk" />;
  }

  return <AuthenticatedDashboard />;
}

function DashboardStatus({ title, detail, action }: { title: string; detail: string; action: string }) {
  return (
    <div className="site-bg flex min-h-screen items-center justify-center px-6">
      <div className="grain" aria-hidden="true" />
      <div className="site-content card w-full max-w-md border border-base-content/10 bg-base-200 shadow-xl">
        <div className="card-body gap-4 p-7">
          <div className="badge badge-ghost font-mono text-xs uppercase tracking-[0.14em]">Workspace</div>
          <h1 className="font-display text-2xl">{title}</h1>
          <p className="text-base-content/60">{detail}</p>
          <a className="btn btn-primary font-display-square" href="/auth?mode=login">{action}</a>
          <a className="link link-hover text-center text-sm text-base-content/50" href="/">Back to HackScout</a>
        </div>
      </div>
    </div>
  );
}

function AuthenticatedDashboard() {
  const { isLoaded, isSignedIn, user } = useUser();
  const [project, setProject] = useState("");
  const [focus, setFocus] = useState<string>(FOCUS_OPTIONS[0].value);
  const [status, setStatus] = useState<"idle" | "ok" | "err">("idle");
  const [statusMsg, setStatusMsg] = useState("");
  const [activeNav, setActiveNav] = useState("overview");

  const focusLabel = useMemo(
    () => FOCUS_OPTIONS.find((o) => o.value === focus)?.label ?? focus,
    [focus]
  );

  const greeting = useMemo(() => {
    const h = new Date().getHours();
    if (h < 12) return "Good morning";
    if (h < 18) return "Good afternoon";
    return "Good evening";
  }, []);

  const dateLabel = new Date().toLocaleDateString(undefined, {
    weekday: "short",
    month: "short",
    day: "numeric",
  });

  if (!isLoaded) {
    return <DashboardStatus title="Checking your workspace." detail="Loading your HackScout session." action="Continue" />;
  }

  if (!isSignedIn || !user) {
    return <DashboardStatus title="Sign in to your workspace." detail="Your scouting runs and MCP connection are tied to your account." action="Sign in" />;
  }

  const firstName = user.firstName || user.username || "Builder";
  const email = user.primaryEmailAddress?.emailAddress || "Workspace member";

  const startRun = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!project.trim()) {
      setStatus("err");
      setStatusMsg("Add a project name or link to start a scout run.");
      return;
    }
    setStatus("ok");
    setStatusMsg(`Brief saved. “${focusLabel}” is queued for ${project.trim()}.`);
  };

  return (
    <div className="site-bg min-h-screen">
      <div className="grain" aria-hidden="true" />
      <div className="site-content">
        <PortalNav active="dashboard" />
        <main className="shell main-y">
          <div className="grid gap-8 lg:grid-cols-[15rem_minmax(0,1fr)] lg:gap-12">
            <aside className="lg:sticky lg:top-24 lg:self-start" aria-label="Workspace navigation">
              <div className="mb-3 px-3 font-mono text-xs uppercase tracking-[0.16em] text-base-content/40">
                Workspace
              </div>
              <ul className="menu rounded-box border border-base-content/10 bg-base-200 p-2">
                {MENU.map((item) => (
                  <li key={item.id}>
                    <a
                      href={item.href}
                      className={activeNav === item.id ? "active" : ""}
                      onClick={() => setActiveNav(item.id)}
                    >
                      <span className="font-mono text-xs opacity-60" aria-hidden="true">
                        {item.icon}
                      </span>
                      {item.label}
                    </a>
                  </li>
                ))}
              </ul>
              <div className="mt-5 flex items-center gap-3 rounded-box border border-base-content/10 bg-base-200 p-3.5">
                <div className="avatar avatar-placeholder">
                  <div className="font-display-square w-9 rounded-lg bg-primary text-primary-content">
                    <span>{firstName.slice(0, 1).toUpperCase()}</span>
                  </div>
                </div>
                <div className="min-w-0">
                  <div className="font-display truncate text-sm">{firstName}</div>
                  <div className="truncate text-xs text-base-content/45">
                    {email}
                  </div>
                </div>
              </div>
            </aside>

            <section className="min-w-0 space-y-6">
              <header className="flex flex-col gap-5 border-b border-base-content/10 pb-8 sm:flex-row sm:items-end sm:justify-between">
                <div>
                  <div className="font-mono text-xs uppercase tracking-[0.14em] text-base-content/40">
                    Overview / {dateLabel}
                  </div>
                  <h1 className="font-display mt-2 text-3xl tracking-tight sm:text-4xl">
                    {greeting}, {firstName}.
                  </h1>
                  <p className="mt-3 max-w-lg text-base text-base-content/55">
                    Start with the build. We’ll find the rooms where it has a real shot.
                  </p>
                </div>
                <div className="flex flex-wrap gap-2">
                  <a className="btn btn-ghost btn-sm border border-base-content/15" href="/docs">
                    Docs
                  </a>
                  <a className="btn btn-primary btn-sm font-display-square" href="#run-title">
                    New run
                  </a>
                </div>
              </header>

              <div className="stats stats-vertical w-full border border-base-content/10 bg-base-200 shadow-sm sm:stats-horizontal">
                <div className="stat place-items-start py-5">
                  <div className="stat-title text-xs">Projects</div>
                  <div className="font-display stat-value text-2xl">0</div>
                  <div className="stat-desc">Add your first build</div>
                </div>
                <div className="stat place-items-start py-5">
                  <div className="stat-title text-xs">Scout runs</div>
                  <div className="font-display stat-value text-2xl">0</div>
                  <div className="stat-desc">No history yet</div>
                </div>
                <div className="stat place-items-start py-5">
                  <div className="stat-title text-xs">Saved targets</div>
                  <div className="font-display stat-value text-2xl">0</div>
                  <div className="stat-desc">Pin events you like</div>
                </div>
                <div className="stat place-items-start py-5">
                  <div className="stat-title text-xs">Endpoint</div>
                  <div className="font-display stat-value text-xl text-primary">Ready</div>
                  <div className="stat-desc">Connect from docs</div>
                </div>
              </div>

              <div className="grid gap-5 xl:grid-cols-[1.4fr_0.75fr]">
                <div className="card border border-base-content/10 bg-base-200">
                  <div className="card-body gap-5 p-6 sm:p-7">
                    <div className="flex items-center gap-2 font-mono text-[0.65rem] uppercase tracking-[0.14em] text-base-content/45">
                      <span className="status status-success animate-pulse" />
                      Ready for a new run
                    </div>
                    <h2 id="run-title" className="font-display text-2xl tracking-tight">
                      What are you building?
                    </h2>
                    <p className="text-sm text-base-content/55">
                      Repo, demo, pitch, or a few words — we’ll turn it into a scoutable brief.
                    </p>

                    <form onSubmit={startRun} className="flex flex-col gap-4" noValidate>
                      <fieldset className="fieldset w-full">
                        <legend className="fieldset-legend font-mono text-[0.65rem] uppercase tracking-[0.12em] text-base-content/45">
                          Project or repo
                        </legend>
                        <input
                          className="input input-bordered w-full bg-base-100"
                          value={project}
                          onChange={(event) => {
                            setProject(event.target.value);
                            if (status !== "idle") {
                              setStatus("idle");
                              setStatusMsg("");
                            }
                          }}
                          placeholder="e.g. a wallet that explains gas fees"
                          autoComplete="off"
                        />
                      </fieldset>

                      <fieldset className="fieldset w-full">
                        <legend className="fieldset-legend font-mono text-[0.65rem] uppercase tracking-[0.12em] text-base-content/45">
                          First question
                        </legend>
                        <select
                          className="select select-bordered w-full bg-base-100"
                          value={focus}
                          onChange={(event) => {
                            setFocus(event.target.value);
                            if (status !== "idle") {
                              setStatus("idle");
                              setStatusMsg("");
                            }
                          }}
                        >
                          {FOCUS_OPTIONS.map((opt) => (
                            <option key={opt.value} value={opt.value}>
                              {opt.label}
                            </option>
                          ))}
                        </select>
                      </fieldset>

                      <div className="flex flex-col gap-2 sm:flex-row sm:items-center">
                        <button className="btn btn-primary font-display-square" type="submit">
                          Start scout run
                          <span aria-hidden="true">↗</span>
                        </button>
                        <span className="font-mono text-xs text-base-content/40">
                          Saves a local brief in this browser
                        </span>
                      </div>

                      {statusMsg && (
                        <div
                          role="status"
                          className={`alert text-sm ${status === "err" ? "alert-error" : "alert-success"}`}
                        >
                          <span>{statusMsg}</span>
                        </div>
                      )}
                    </form>
                  </div>
                </div>

                <div className="flex flex-col gap-5" id="targets">
                  <div className="card border border-base-content/10 bg-base-200">
                    <div className="card-body gap-3 p-6">
                      <div className="font-mono text-xs uppercase tracking-[0.14em] text-base-content/45">
                        Scout signal
                      </div>
                      <h2 className="font-display text-xl">Next useful question</h2>
                      <p className="text-base text-base-content/55">
                        Compare the target, the track, and the crowd in one pass.
                      </p>
                      <a href="#run-title" className="link link-primary font-display text-sm no-underline hover:underline">
                        Start with your project →
                      </a>
                    </div>
                  </div>

                  <div className="card border border-primary/25 bg-primary/10">
                    <div className="card-body gap-3 p-6">
                      <div className="font-mono text-xs uppercase tracking-[0.14em] text-base-content/55">
                        MCP endpoint
                      </div>
                      <h2 className="font-display text-lg">Connect a client</h2>
                      <p className="text-base text-base-content/65">
                        Drop your workspace URL into Cursor, Claude, or any MCP host.
                      </p>
                      <a href="/docs#connection" className="link link-primary font-display text-sm no-underline hover:underline">
                        Connection guide →
                      </a>
                    </div>
                  </div>
                </div>
              </div>

              <section id="runs" aria-labelledby="recent-title">
                <div className="mb-4 flex flex-col gap-2 sm:flex-row sm:items-end sm:justify-between">
                  <div id="projects">
                    <div className="font-mono text-xs uppercase tracking-[0.14em] text-base-content/40">
                      Workspace activity
                    </div>
                    <h2 id="recent-title" className="font-display mt-1 text-2xl tracking-tight">
                      Scout runs
                    </h2>
                  </div>
                  <span className="font-mono text-xs text-base-content/40">quick · deep · oracle</span>
                </div>

                <div className="overflow-hidden rounded-box border border-base-content/10 bg-base-200">
                  <ul className="menu w-full p-0">
                    {RECENT_RUNS.map((run) => (
                      <li key={run.title} className="border-b border-base-content/10 last:border-b-0">
                        <div className="flex flex-wrap items-center gap-3 rounded-none px-5 py-4 hover:bg-base-300">
                          <span
                            className={`status ${run.ready ? "status-primary" : "status-neutral"}`}
                            aria-hidden="true"
                          />
                          <div className="min-w-0 flex-1">
                            <div className="font-display text-sm">{run.title}</div>
                            <div className="text-xs text-base-content/50">{run.detail}</div>
                          </div>
                          <span className="badge badge-primary badge-outline badge-sm font-mono">
                            {run.mode}
                          </span>
                          <span className="font-mono text-[0.65rem] text-base-content/40">
                            {run.meta}
                          </span>
                        </div>
                      </li>
                    ))}
                  </ul>
                </div>
              </section>
            </section>
          </div>
        </main>
      </div>
    </div>
  );
}
