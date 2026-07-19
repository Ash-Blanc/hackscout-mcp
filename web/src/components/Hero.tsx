import { Reveal } from "../lib/motion";

const TERMS = ["Where to submit", "Which track", "How to differentiate"];

export function Hero() {
  return (
    <section className="section-y-hero" id="top">
      <div className="shell-landing flex flex-col gap-6">
        <Reveal>
          <div className="badge badge-outline gap-2 border-base-content/15 bg-base-200 py-3.5 font-mono text-[0.8rem] uppercase tracking-[0.14em] text-base-content/70">
            <span className="status status-success status-sm" />
            Remote MCP server
          </div>
        </Reveal>

        <Reveal delay={60}>
          <h1 className="font-display max-w-[14ch] text-5xl leading-[1.05] tracking-tight sm:text-6xl lg:text-7xl">
            Hackathon intelligence
            <span className="mt-1 block text-base-content/55"> for builders who already ship.</span>
          </h1>
        </Reveal>

        <Reveal delay={120}>
          <p className="max-w-lg text-lg leading-relaxed text-base-content/65 sm:text-xl">
            Pick the event, own the track, stand out — fit scores, winner patterns, and public gallery
            intel. Not another listing feed.
          </p>
        </Reveal>

        <Reveal delay={180} className="flex flex-wrap gap-3 pt-1">
          <a className="btn btn-primary btn-lg font-display-square" href="#install">
            Install in two minutes
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" aria-hidden="true">
              <path d="M12 5v14M5 12l7 7 7-7" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
          </a>
          <a className="btn btn-ghost btn-lg border border-base-content/15" href="#workflow">
            See the workflow
          </a>
        </Reveal>

        <Reveal delay={240} className="flex flex-wrap items-center gap-3 pt-1 text-base text-base-content/70">
          <span className="font-mono text-xs uppercase tracking-[0.16em] text-base-content/40">Answers</span>
          {TERMS.map((t, i) => (
            <span key={t} className="inline-flex items-center gap-3">
              {t}
              {i < TERMS.length - 1 && <span className="text-base-content/25">·</span>}
            </span>
          ))}
        </Reveal>

        <Reveal delay={280} className="mt-6 max-w-3xl">
          <div className="mockup-code border border-base-content/10 bg-base-200 text-base shadow-xl">
            <pre data-prefix="›">
              <code>
                run_scout_agent(<span className="text-primary">submission_advisor</span>, mode=
                <span className="text-secondary">&quot;oracle&quot;</span>)
              </code>
            </pre>
            <pre data-prefix="›" className="text-base-content/45">
              <code>ranking targets · winner editions · gallery neighbors</code>
            </pre>
            <pre data-prefix="✓" className="text-success">
              <code>best fit · ETHGlobal · DeFi · 0.87</code>
            </pre>
          </div>
        </Reveal>
      </div>
    </section>
  );
}
