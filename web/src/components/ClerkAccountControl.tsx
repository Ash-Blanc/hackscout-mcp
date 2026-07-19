import { Show, UserButton } from "@clerk/react";
import { useClerkEnabled } from "../lib/clerk";

export function ClerkAccountControl() {
  const clerkEnabled = useClerkEnabled();

  if (!clerkEnabled) {
    return <a className="btn btn-outline btn-sm hidden sm:inline-flex" href="/auth?mode=signup">Get the server</a>;
  }

  return (
    <Show
      when="signed-in"
      fallback={<a className="btn btn-outline btn-sm hidden sm:inline-flex" href="/auth?mode=signup">Get the server</a>}
    >
      <UserButton />
    </Show>
  );
}
