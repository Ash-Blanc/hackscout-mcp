import { useState } from "react";

export function CodeBlock({ label, code }: { label: string; code: string }) {
  const [copied, setCopied] = useState(false);
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(code);
      setCopied(true);
      setTimeout(() => setCopied(false), 1600);
    } catch {
      /* clipboard may be blocked; ignore */
    }
  };

  return (
    <div className="overflow-hidden rounded-box border border-base-content/10 bg-base-100">
      <div className="flex items-center justify-between border-b border-base-content/10 bg-base-200 px-4 py-2.5">
        <span className="font-mono text-xs uppercase tracking-[0.12em] text-base-content/45">
          {label}
        </span>
        <button type="button" className="btn btn-ghost btn-sm font-mono" onClick={copy} aria-label="Copy code">
          {copied ? "Copied" : "Copy"}
        </button>
      </div>
      <pre className="overflow-x-auto p-4 font-mono text-base leading-relaxed text-base-content/70">
        <code>{code}</code>
      </pre>
    </div>
  );
}
