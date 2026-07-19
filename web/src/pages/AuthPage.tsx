import { FormEvent, useState } from "react";

type AuthMode = "signup" | "login";

function getMode(): AuthMode {
  return new URLSearchParams(window.location.search).get("mode") === "login" ? "login" : "signup";
}

export function AuthPage() {
  const [mode, setMode] = useState<AuthMode>(getMode);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");

  const switchMode = (next: AuthMode) => {
    setMode(next);
    setError("");
    window.history.replaceState({}, "", `/auth?mode=${next}`);
  };

  const submit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (mode === "signup" && name.trim().length < 2) {
      setError("Add your name so the workspace can greet you.");
      return;
    }
    if (!email.includes("@")) {
      setError("Enter a valid email address.");
      return;
    }
    if (password.length < 8) {
      setError("Use at least 8 characters for your password.");
      return;
    }

    window.localStorage.setItem(
      "hackscout.session",
      JSON.stringify({ name: name.trim() || email.split("@")[0], email })
    );
    window.location.assign("/dashboard");
  };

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

            <div role="tablist" className="tabs tabs-bordered">
              <button
                type="button"
                role="tab"
                className={`tab ${mode === "signup" ? "tab-active" : ""}`}
                aria-selected={mode === "signup"}
                onClick={() => switchMode("signup")}
              >
                Create account
              </button>
              <button
                type="button"
                role="tab"
                className={`tab ${mode === "login" ? "tab-active" : ""}`}
                aria-selected={mode === "login"}
                onClick={() => switchMode("login")}
              >
                Log in
              </button>
            </div>

            <form className="flex flex-col gap-4" onSubmit={submit} noValidate>
              {mode === "signup" && (
                <fieldset className="fieldset w-full">
                  <legend className="fieldset-legend text-xs">Name</legend>
                  <input
                    className="input input-bordered w-full bg-base-100"
                    value={name}
                    onChange={(event) => setName(event.target.value)}
                    autoComplete="name"
                    placeholder="Your name"
                  />
                </fieldset>
              )}
              <fieldset className="fieldset w-full">
                <legend className="fieldset-legend text-xs">Email</legend>
                <input
                  type="email"
                  className="input input-bordered w-full bg-base-100"
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                  autoComplete="email"
                  placeholder="you@studio.dev"
                />
              </fieldset>
              <fieldset className="fieldset w-full">
                <legend className="fieldset-legend text-xs">Password</legend>
                <input
                  type="password"
                  className="input input-bordered w-full bg-base-100"
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                  autoComplete={mode === "signup" ? "new-password" : "current-password"}
                  placeholder="8+ characters"
                />
              </fieldset>

              {error && (
                <div role="alert" className="alert alert-error text-sm">
                  <span>{error}</span>
                </div>
              )}

              <button className="btn btn-primary btn-lg mt-1 font-display-square" type="submit">
                {mode === "signup" ? "Create workspace" : "Enter workspace"}
                <span aria-hidden="true">↗</span>
              </button>
            </form>

            <p className="text-center text-xs text-base-content/40">
              You can connect the MCP server from the workspace after signing in.
            </p>
          </div>
        </div>

        <a className="link link-hover mt-5 text-xs text-base-content/45" href="/">
          ← Back to HackScout
        </a>
      </div>
    </div>
  );
}
