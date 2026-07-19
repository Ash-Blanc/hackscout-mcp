import { SignIn, SignUp } from "@clerk/react";
import { useClerkEnabled } from "../lib/clerk";

export function AuthPage() {
  const clerkEnabled = useClerkEnabled();
  const mode = new URLSearchParams(window.location.search).get("mode") === "login" ? "login" : "signup";

  return (
    <div className="site-bg flex min-h-screen items-center justify-center px-6 py-14 sm:px-10 lg:px-16">
      <div className="grain" aria-hidden="true" />
      <div className="site-content flex w-full max-w-lg flex-col items-center">
        <a href="/" className="btn btn-ghost mb-8 gap-2 normal-case" aria-label="Back to HackScout home">
          <span className="grid h-8 w-8 place-items-center rounded-lg bg-primary text-primary-content">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" aria-hidden="true">
              <path d="M12 2 3 7v10l9 5 9-5V7l-9-5Z" stroke="currentColor" strokeWidth="1.6" strokeLinejoin="round" />
              <circle cx="12" cy="12" r="2.4" fill="currentColor" />
            </svg>
          </span>
          <span className="font-display">HackScout</span>
          <span className="badge badge-sm badge-outline font-mono">MCP</span>
        </a>

        <div className="card w-full border border-base-content/10 bg-base-200 shadow-xl">
          <div className="card-body gap-5 p-7 sm:p-9">
            <div>
              <div className="badge badge-ghost mb-3 font-mono text-xs uppercase tracking-[0.14em]">
                Workspace access
              </div>
              <h1 id="auth-title" className="font-display text-3xl tracking-tight">
                {mode === "signup" ? "Set up your scout desk." : "Welcome back, builder."}
              </h1>
              <p className="mt-3 text-base text-base-content/55">
                {mode === "signup"
                  ? "Save projects, scouting runs, and the targets worth a closer look."
                  : "Pick up where your last scouting run left off."}
              </p>
            </div>
            {clerkEnabled ? (
              <div className="flex justify-center">
                {mode === "signup" ? (
                  <SignUp
                    routing="path"
                    path="/auth"
                    signInUrl="/auth?mode=login"
                    forceRedirectUrl="/dashboard"
                  />
                ) : (
                  <SignIn
                    routing="path"
                    path="/auth"
                    signUpUrl="/auth?mode=signup"
                    forceRedirectUrl="/dashboard"
                  />
                )}
              </div>
            ) : (
              <div role="alert" className="alert alert-info text-sm">
                <span>Add <code>VITE_CLERK_PUBLISHABLE_KEY</code> to <code>web/.env.local</code>, then rebuild to enable workspace access.</span>
              </div>
            )}
          </div>
        </div>

        <a className="link link-hover mt-5 text-xs text-base-content/45" href="/">
          ← Back to HackScout
        </a>
      </div>
    </div>
  );
}
