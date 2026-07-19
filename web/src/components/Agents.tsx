import { Reveal } from "../lib/motion";
import { AGENTS } from "../content";

export function Agents() {
  return (
    <section className="section-y" id="agents">
      <div className="shell-landing">
        <Reveal className="mb-10 max-w-md">
          <div className="badge badge-ghost mb-3 font-mono text-xs uppercase tracking-[0.16em]">
            Scout agents
          </div>
          <h2 className="font-display text-3xl tracking-tight sm:text-4xl">One job each. Chain or go oracle.</h2>
        </Reveal>

        <div className="flex flex-col gap-3">
          {AGENTS.map((a, i) => (
            <Reveal key={a.id} delay={i * 40}>
              <div className="flex flex-col gap-3 rounded-box border border-base-content/10 bg-base-200 px-5 py-4 transition hover:border-base-content/20 hover:bg-base-300 sm:flex-row sm:items-center sm:gap-6">
                <div className="flex min-w-0 flex-1 items-center gap-2.5">
                  <span className="status status-primary" />
                  <code className="truncate font-mono text-base">{a.id}</code>
                </div>
                <div className="font-display min-w-0 flex-1 text-base sm:text-lg">{a.role}</div>
                <p className="min-w-0 flex-[1.2] text-sm text-base-content/50 sm:text-base">{a.blurb}</p>
                {a.mode ? (
                  <span className="badge badge-primary font-mono uppercase">{a.mode}</span>
                ) : (
                  <span className="hidden w-14 sm:block" />
                )}
              </div>
            </Reveal>
          ))}
        </div>
      </div>
    </section>
  );
}
