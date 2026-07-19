export function PortalNav({ active = "" }: { active?: string }) {
  return (
    <div className="shell-nav navbar sticky top-0 z-50 min-h-16 border-b border-base-content/10 bg-base-100/90 backdrop-blur-xl">
      <div className="shell flex w-full items-center justify-between gap-3">
        <a href="/" className="btn btn-ghost gap-2 px-2 normal-case" aria-label="HackScout home">
          <span className="grid h-8 w-8 place-items-center rounded-lg border border-primary/40 bg-primary/15 text-primary">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" aria-hidden="true">
              <path d="M12 2 3 7v10l9 5 9-5V7l-9-5Z" stroke="currentColor" strokeWidth="1.6" strokeLinejoin="round" />
              <circle cx="12" cy="12" r="2.4" fill="currentColor" />
            </svg>
          </span>
          <span className="font-display text-base">HackScout</span>
          <span className="badge badge-sm badge-primary badge-outline font-mono">MCP</span>
        </a>

        <div className="flex items-center gap-2 sm:gap-4">
          <ul className="menu menu-horizontal hidden gap-1 px-0 sm:flex">
            <li>
              <a
                href="/docs"
                className={active === "docs" ? "active text-primary" : "text-base-content/65"}
              >
                Docs
              </a>
            </li>
            <li>
              <a
                href="/dashboard"
                className={active === "dashboard" ? "active text-primary" : "text-base-content/65"}
              >
                Dashboard
              </a>
            </li>
          </ul>
          <a className="btn btn-outline btn-sm hidden sm:inline-flex" href="/auth?mode=signup">
            Get the server
          </a>
        </div>
      </div>
    </div>
  );
}
