import { CodeBlock } from "../components/CodeBlock";
import { PortalNav } from "../components/PortalNav";
import { INSTALL_STEPS } from "../content";

const TOOLS: [string, string][] = [
  ["analyze_project", "Turn a repo, demo, pitch, or README into a project profile."],
  ["rank_best_targets", "Score hackathons against the project and explain the fit."],
  ["suggest_track_strategy", "Choose a track and shape the positioning narrative."],
  ["build_winner_playbook", "Map prior winners and similar events onto the build."],
  ["suggest_differentiation_moves", "Find public-gallery neighbors and concrete ways to stand apart."],
];

const ARCH = [
  { code: "client", text: "MCP client asks the next question" },
  { code: "agents", text: "Scoped research ladders coordinate tools" },
  { code: "tools", text: "Discovery, fit, winners, and gallery intel" },
  { code: "storage", text: "Seed and normalized records stay inspectable" },
];

export function DocsPage() {
  return (
    <div className="site-bg min-h-screen">
      <div className="grain" aria-hidden="true" />
      <div className="site-content">
        <PortalNav active="docs" />
        <main className="shell main-y">
          <div className="grid gap-12 lg:grid-cols-[15rem_minmax(0,1fr)] lg:gap-20">
            <aside className="lg:sticky lg:top-24 lg:self-start" aria-label="Documentation sections">
              <div className="font-mono text-xs uppercase tracking-[0.16em] text-base-content/40">
                Documentation
              </div>
              <p className="font-display mt-3 max-w-[13ch] text-xl leading-tight">Build your scouting loop.</p>
              <ul className="menu mt-5 rounded-box border border-base-content/10 bg-base-200 p-2">
                <li>
                  <a href="#usage">Start here</a>
                </li>
                <li>
                  <a href="#tools">Tools reference</a>
                </li>
                <li>
                  <a href="#connection">Workspace connection</a>
                </li>
                <li>
                  <a href="#architecture">Architecture</a>
                </li>
              </ul>
              <a className="btn btn-primary btn-sm mt-5 w-full font-display-square" href="/auth?mode=signup">
                Open the workspace ↗
              </a>
            </aside>

            <article className="min-w-0 max-w-3xl space-y-14">
              <header>
                <div className="badge badge-ghost mb-3 font-mono text-xs uppercase tracking-[0.14em]">
                  HackScout MCP / Docs
                </div>
                <h1 className="font-display text-4xl tracking-tight sm:text-5xl">
                  From project brief to a sharper submission.
                </h1>
                <p className="mt-5 max-w-xl text-base leading-relaxed text-base-content/60 sm:text-lg">
                  Connect HackScout to an MCP client, run atomic tools when you want control, or let a
                  scout agent carry a research ladder from discovery to differentiation.
                </p>
              </header>

              <section id="usage" className="space-y-5">
                <div className="flex gap-4">
                  <span className="font-mono text-sm text-primary">01</span>
                  <div>
                    <h2 className="font-display text-2xl">Start here</h2>
                    <p className="mt-1.5 text-base text-base-content/55">
                      Install the server, then point your client at the local command.
                    </p>
                  </div>
                </div>
                <div className="space-y-4">
                  {INSTALL_STEPS.map((step) => (
                    <CodeBlock key={step.label} label={step.label} code={step.code} />
                  ))}
                </div>
              </section>

              <section id="tools" className="space-y-5">
                <div className="flex gap-4">
                  <span className="font-mono text-sm text-primary">02</span>
                  <div>
                    <h2 className="font-display text-2xl">Tools reference</h2>
                    <p className="mt-1.5 text-base text-base-content/55">
                      Use one tool at a time when you already know the next question.
                    </p>
                  </div>
                </div>
                <div className="overflow-x-auto rounded-box border border-base-content/10 bg-base-200">
                  <table className="table">
                    <thead>
                      <tr>
                        <th>Tool</th>
                        <th>What it does</th>
                      </tr>
                    </thead>
                    <tbody>
                      {TOOLS.map(([name, description]) => (
                        <tr key={name}>
                          <td>
                            <code className="font-mono text-sm text-primary">{name}</code>
                          </td>
                          <td className="text-base text-base-content/65">{description}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </section>

              <section id="connection" className="space-y-5">
                <div className="flex gap-4">
                  <span className="font-mono text-sm text-primary">03</span>
                  <div>
                    <h2 className="font-display text-2xl">Workspace connection</h2>
                    <p className="mt-1.5 text-base text-base-content/55">
                      Your workspace provides the remote MCP endpoint. Keep it private and add it to the
                      client you already use.
                    </p>
                  </div>
                </div>
                <div className="card border border-base-content/10 bg-base-200">
                  <div className="card-body flex-col items-start gap-4 p-6 sm:flex-row sm:items-center">
                    <code className="badge badge-outline font-mono">HACKSCOUT_MCP_URL</code>
                    <span className="flex-1 text-base text-base-content/60">
                      Copy the endpoint from your dashboard after signing in. The service handles the rest.
                    </span>
                    <a className="btn btn-ghost btn-sm border border-base-content/15" href="/auth?mode=signup">
                      Open your workspace ↗
                    </a>
                  </div>
                </div>
              </section>

              <section id="architecture" className="space-y-5">
                <div className="flex gap-4">
                  <span className="font-mono text-sm text-primary">04</span>
                  <div>
                    <h2 className="font-display text-2xl">Architecture</h2>
                    <p className="mt-1.5 text-base text-base-content/55">
                      HackScout keeps domain tools small, composes them into scoped agents, and stores seed
                      records for a dependable starting point.
                    </p>
                  </div>
                </div>
                <div className="grid gap-4 sm:grid-cols-2">
                  {ARCH.map((item) => (
                    <div key={item.code} className="rounded-box border border-base-content/10 bg-base-200 p-5">
                      <code className="font-mono text-sm text-primary">{item.code}</code>
                      <p className="mt-2 text-base text-base-content/55">{item.text}</p>
                    </div>
                  ))}
                </div>
              </section>
            </article>
          </div>
        </main>
      </div>
    </div>
  );
}
