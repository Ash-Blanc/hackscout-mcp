import { Reveal } from "../lib/motion";
import { FLOW } from "../content";

export function Workflow() {
  return (
    <section className="section-y" id="workflow">
      <div className="shell-landing">
        <Reveal className="mb-10 max-w-md">
          <div className="badge badge-ghost mb-3 font-mono text-xs uppercase tracking-[0.16em]">
            The loop
          </div>
          <h2 className="font-display text-3xl tracking-tight sm:text-4xl">Repo in. Differentiated submission out.</h2>
        </Reveal>

        <ul className="steps steps-vertical w-full lg:steps-horizontal">
          {FLOW.map((f, i) => (
            <li key={f.step} className={`step ${i === 0 ? "step-primary" : ""}`} data-content={f.step}>
              <Reveal delay={i * 50} className="mt-3 text-left lg:mt-4 lg:max-w-[12rem]">
                <h3 className="font-display text-base">{f.title}</h3>
                <p className="mt-1 text-sm leading-snug text-base-content/50">{f.detail}</p>
                <code className="badge badge-ghost mt-2 font-mono text-xs">{f.tool}</code>
              </Reveal>
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
}
