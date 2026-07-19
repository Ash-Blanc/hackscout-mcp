import { useEffect, useState } from "react";
import { NAV } from "../content";
import { useMagnetic } from "../lib/motion";

export function Nav() {
  const [scrolled, setScrolled] = useState(false);
  const [open, setOpen] = useState(false);
  const cta = useMagnetic<HTMLAnchorElement>(0.25);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 16);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  return (
    <div
      className={`shell-nav navbar sticky top-0 z-50 min-h-16 backdrop-blur-xl border-b border-base-content/10 ${
        scrolled ? "bg-base-100/90" : "bg-base-100/70"
      }`}
    >
      <div className="shell-landing flex w-full items-center gap-3">
        <div className="navbar-start flex-1">
          <a href="/" className="btn btn-ghost gap-2 px-2 normal-case" aria-label="HackScout home">
            <span className="grid h-8 w-8 place-items-center rounded-lg border border-primary/40 bg-primary/15 text-primary">
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" aria-hidden="true">
                <path d="M12 2 3 7v10l9 5 9-5V7l-9-5Z" stroke="currentColor" strokeWidth="1.6" strokeLinejoin="round" />
                <circle cx="12" cy="12" r="2.4" fill="currentColor" />
              </svg>
            </span>
            <span className="font-display text-base tracking-tight">HackScout</span>
            <span className="badge badge-sm badge-primary badge-outline font-mono">MCP</span>
          </a>
        </div>

        <div className="navbar-center hidden lg:flex">
          <ul className="menu menu-horizontal gap-1 px-1">
            {NAV.map((n) => (
              <li key={n.href}>
                <a href={n.href} className="text-base text-base-content/70 hover:text-base-content">
                  {n.label}
                </a>
              </li>
            ))}
          </ul>
        </div>

        <div className="navbar-end gap-2">
          <a ref={cta} className="btn btn-primary btn-sm font-display-square hidden sm:inline-flex" href="/auth?mode=signup">
            Get the server
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" aria-hidden="true">
              <path d="M7 17 17 7M9 7h8v8" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
          </a>

          <div className={`dropdown dropdown-end lg:hidden ${open ? "dropdown-open" : ""}`}>
            <button
              type="button"
              tabIndex={0}
              className="btn btn-ghost btn-square"
              aria-label="Toggle menu"
              aria-expanded={open}
              onClick={() => setOpen((v) => !v)}
            >
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" aria-hidden="true">
                <path d="M4 7h16M4 12h16M4 17h16" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
              </svg>
            </button>
            <ul
              tabIndex={0}
              className="menu dropdown-content mt-3 w-56 rounded-box border border-base-content/10 bg-base-200 p-2 shadow-xl"
            >
              {NAV.map((n) => (
                <li key={n.href}>
                  <a href={n.href} onClick={() => setOpen(false)}>
                    {n.label}
                  </a>
                </li>
              ))}
              <li>
                <a href="/auth?mode=signup" className="text-primary" onClick={() => setOpen(false)}>
                  Get the server
                </a>
              </li>
            </ul>
          </div>
        </div>
      </div>
    </div>
  );
}
