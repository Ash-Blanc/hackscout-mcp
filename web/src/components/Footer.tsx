import { Reveal } from "../lib/motion";
import { FOOTER_LINKS } from "../content";

export function Footer() {
  return (
    <footer className="border-t border-base-content/10 bg-base-200/60 section-y" id="docs">
      <div className="shell-landing">
        <Reveal className="grid gap-12 pb-12 lg:grid-cols-[1.1fr_1.6fr] lg:gap-16">
          <div className="flex flex-col items-start gap-4">
            <a href="#top" className="btn btn-ghost gap-2 px-2 normal-case">
              <span className="grid h-8 w-8 place-items-center rounded-lg bg-primary text-primary-content">
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" aria-hidden="true">
                  <path d="M12 2 3 7v10l9 5 9-5V7l-9-5Z" stroke="currentColor" strokeWidth="1.6" strokeLinejoin="round" />
                  <circle cx="12" cy="12" r="2.4" fill="currentColor" />
                </svg>
              </span>
              <span className="font-display">HackScout</span>
              <span className="badge badge-sm badge-outline font-mono">MCP</span>
            </a>
            <p className="max-w-xs text-base text-base-content/50">
              Hackathon intelligence for builders who already ship.
            </p>
            <a className="btn btn-outline btn-sm" href="/auth?mode=signup">
              Open the workspace
            </a>
          </div>

          <div className="grid grid-cols-2 gap-6 sm:grid-cols-3">
            {FOOTER_LINKS.map((col) => (
              <div key={col.title}>
                <h4 className="mb-3 font-mono text-xs uppercase tracking-[0.14em] text-base-content/40">
                  {col.title}
                </h4>
                <ul className="menu p-0">
                  {col.links.map((l) => (
                    <li key={l.label}>
                      <a href={l.href} className="px-0 text-base text-base-content/65 hover:bg-transparent hover:text-primary">
                        {l.label}
                      </a>
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </Reveal>

        <div className="flex flex-wrap justify-between gap-3 border-t border-base-content/10 pt-6 font-mono text-sm text-base-content/40">
          <span>© {new Date().getFullYear()} HackScout</span>
          <span>Remote MCP · private workspace</span>
        </div>
      </div>
    </footer>
  );
}
