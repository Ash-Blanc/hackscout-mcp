import { Reveal } from "../lib/motion";
import { CAPABILITIES } from "../content";

export function Capabilities() {
  return (
    <section className="section-y" id="capabilities">
      <div className="shell-landing">
        <Reveal className="mb-10 max-w-md">
          <div className="badge badge-ghost mb-3 font-mono text-xs uppercase tracking-[0.16em]">
            What it does
          </div>
          <h2 className="font-display text-3xl tracking-tight sm:text-4xl">The whole submission decision.</h2>
        </Reveal>

        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {CAPABILITIES.map((c, i) => (
            <Reveal key={c.tag} delay={i * 50}>
              <div className="card h-full border border-base-content/10 bg-base-200 transition hover:-translate-y-0.5 hover:border-primary/35">
                <div className="card-body gap-3 p-6">
                  <div className="flex items-center justify-between">
                    <span className="badge badge-primary badge-outline font-mono text-xs uppercase tracking-wider">
                      {c.tag}
                    </span>
                    <span className="font-mono text-sm text-base-content/40">0{i + 1}</span>
                  </div>
                  <h3 className="font-display card-title text-lg">{c.title}</h3>
                  <p className="text-base leading-snug text-base-content/55">{c.body}</p>
                </div>
              </div>
            </Reveal>
          ))}
        </div>
      </div>
    </section>
  );
}
