import { ClerkProvider } from "@clerk/react";
import { createContext, useContext, type ReactNode } from "react";

const publishableKey = import.meta.env.VITE_CLERK_PUBLISHABLE_KEY;
const ClerkEnabledContext = createContext(false);

const appearance = {
  variables: {
    colorPrimary: "#5b8cff",
    colorBackground: "#0c1214",
    colorInputBackground: "#070b0c",
    colorInputText: "#f2f7f7",
    colorText: "#f2f7f7",
    colorTextSecondary: "#a9b6bd",
    colorNeutral: "#a9b6bd",
    borderRadius: "0.625rem",
  },
};

export function ClerkRoot({ children }: { children: ReactNode }) {
  if (!publishableKey) {
    return <ClerkEnabledContext.Provider value={false}>{children}</ClerkEnabledContext.Provider>;
  }

  return (
    <ClerkProvider
      publishableKey={publishableKey}
      afterSignOutUrl="/"
      signInFallbackRedirectUrl="/dashboard"
      signUpFallbackRedirectUrl="/dashboard"
      appearance={appearance}
    >
      <ClerkEnabledContext.Provider value>{children}</ClerkEnabledContext.Provider>
    </ClerkProvider>
  );
}

export function useClerkEnabled() {
  return useContext(ClerkEnabledContext);
}
