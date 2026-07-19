# Docs, Auth, and Workspace Flow

## Design Read

The docs page is an indexed field guide, the auth page is a single decision, and the dashboard is the working instrument. All three bind to `DESIGN.md`.

## Primary flow

```text
Landing page
    ↓ Get the server
Auth: Create account / Log in
    ↓ valid form
Dashboard: workspace overview
    ↓ Start scout run
Project brief → scouting question → ready status
```

### Entry points

- `/auth?mode=signup` from the landing navigation, hero-adjacent connection section, and footer.
- `/auth?mode=login` from the auth tab.
- `/docs` from the primary navigation and footer.
- `/dashboard` from the auth success state and portal navigation.

### State coverage

| Surface | Loading | Empty | Success | Error / recovery |
|---|---|---|---|---|
| Auth | submit button remains clear | blank fields | local session and redirect | inline validation, focus stays in form |
| Dashboard run | ready panel | no project brief | ready status message | missing project prompt |
| Docs | direct deep link | not applicable | anchored section | unknown route returns to landing |

The current static client stores the session locally to demonstrate the flow. A production auth service should replace that storage and preserve `returnTo` when a session expires.

## Components

### Portal navigation

Use the shared brand, one active route, and one primary “Get the server” action. At mobile width, hide secondary portal links while keeping the primary action reachable.

### Docs layout

Use a sticky section index beside ruled editorial content. Tool names and connection values use the utility face. Code blocks remain the existing `CodeBlock` component.

### Auth card

One form per view with a two-option tablist. Required fields are name/email/password for account creation and email/password for login. Errors use `role="alert"`; input focus remains visible and keyboard order follows visual order.

### Dashboard workspace

Use a compact left rail, one main “Start scout run” action, a project brief form, and a ruled recent-runs list. Empty state copy should explain the next action instead of presenting placeholder metrics.

## Accessibility and responsive behavior

- All controls are native links, buttons, inputs, or selects.
- Focus uses the locked lime outline; errors are announced with `role="alert"` and success with `role="status"`.
- The docs index becomes a wrapping horizontal list below 900px.
- Dashboard rail becomes a horizontal workspace menu below 900px; the run form stacks below 680px.
- Touch targets use the existing button padding and remain at least 44px high in the portal.
- Existing reduced-motion rules disable nonessential transitions.

## Pre-Flight

- [x] All new screens use the locked palette, type pairing, radius, spacing, and motion.
- [x] One primary action per view: connect on landing/auth, start a scout run in the dashboard.
- [x] Auth validation, empty run, success, and deep-link states are covered.
- [x] Keyboard focus, alert/status announcements, and responsive layouts are covered.
- [x] No open-source or implementation-stack language is used in public website copy.
- [x] The signature scout-lime signal remains the only branded accent.

Self-critique: distinctiveness 3/4; hierarchy 4/4; consistency 4/4; accessibility 3/4; state coverage 3/4; copy 3/4; restraint 4/4; motion 3/4. Total: 27/32.

## Build handoff

Target: `react-vite-tailwind-engineer` (pure React/Vite SPA).

Implement exactly this spec. Theme the existing bespoke token system with `DESIGN.md`; do not redesign or re-implement the established brand components. The implementation is in `web/src/pages/`, `web/src/components/PortalNav.tsx`, and `web/src/styles/portal.css`.
