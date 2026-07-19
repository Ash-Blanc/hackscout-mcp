import { Reveal } from "../lib/motion";
import { INSTALL_STEPS } from "../content";
import { CodeBlock } from "./CodeBlock";

export function Install() {
  return (
    <section className="section-y" id="install">
      <div className="shell-landing">
        <Reveal className="mb-10 max-w-md">
          <div className="badge badge-ghost mb-3 font-mono text-xs uppercase tracking-[0.16em]">
            Connect
          </div>
          <h2 className="font-display text-3xl tracking-tight sm:text-4xl">Two minutes to a live endpoint.</h2>
        </Reveal>

        <div className="grid gap-5 lg:grid-cols-[1.45fr_1fr] lg:gap-6">
          <div className="flex flex-col gap-4">
            {INSTALL_STEPS.map((s, i) => (
              <Reveal key={s.label} delay={i * 60}>
                <CodeBlock label={s.label} code={s.code} />
              </Reveal>
            ))}
          </div>

          <Reveal delay={60} className="flex flex-col gap-4">
            <div className="card border border-base-content/10 bg-base-200">
              <div className="card-body gap-3 p-6">
                <h3 className="font-display card-title text-lg">Remote MCP</h3>
                <p className="text-base text-base-content/60">
                  Sign in, copy your workspace URL, drop it into any MCP client.
                </p>
                <div className="card-actions">
                  <a className="btn btn-primary font-display-square" href="/auth?mode=signup">
                    Get your endpoint ↗
                  </a>
                </div>
              </div>
            </div>

            <div className="card border border-primary/30 bg-primary/10">
              <div className="card-body gap-2 p-6">
                <h3 className="font-display card-title text-lg">Guardrail</h3>
                <p className="text-base text-base-content/70">
                  Public galleries only. No auth bypass. No invented winners.
                </p>
              </div>
            </div>
          </Reveal>
        </div>
      </div>
    </section>
  );
}
