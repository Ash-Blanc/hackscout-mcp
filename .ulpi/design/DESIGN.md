---
project: hackscout
register: product
aesthetic_direction: technical / utilitarian
color_strategy: restrained
design_system: bespoke CSS tokens
design_variance: 6
motion_intensity: 3
visual_density: 6
---

## Design Read

HackScout should feel like a focused instrument for making a high-stakes submission decision: dark, exact, and quietly energetic.

## Signature

The voltage-blue signal marks the next useful action, the active workspace state, and the connection between project input and scouting output.

## Color (locked)

| role | hex | use |
|---|---|---|
| background | #08090b | page field |
| surface | #0e1014 | working surfaces |
| elevated | #161922 | hover and raised controls |
| text | #f4f5f7 | primary copy |
| muted | #b7bcc6 | supporting copy |
| subtle | #828996 | metadata |
| border | rgba(255,255,255,.08) | structure |
| accent | #5b8cff | primary action and scout signal |
| success | #5fd6a0 | completed or ready state |
| warning | #f0b65a | caution |
| danger | #ff6b6b | validation error |
| info | #6fb6ff | secondary data signal |

Text uses the existing token pairs and must remain WCAG AA compliant. Large display text and accent controls use the existing high-contrast pairs.

## Type (locked)

| role | family | use |
|---|---|---|
| display | Geist Pixel | headings, buttons, brand marks |
| body | Inter | explanatory and form copy |
| utility | JetBrains Mono | labels, endpoints, tool names, metadata |

Geist Pixel uses the Google Fonts `ELSH` axis at the grid position for HackScout. It replaces Space Grotesk; body and utility faces remain quiet and readable.

## Scales (locked)

- Spacing: existing 4px rhythm (`--sp-*` tokens).
- Radius: existing `sm 6px`, `md 10px`, `lg 16px`, `xl 22px`, pill.
- Motion: existing `--ease` and `--ease-out`; 180ms / 400ms / 700ms. No bounce. Reduced motion is honored.
- Layout: existing 1180px container, 64px navigation, 560 / 680 / 900px responsive transitions.

## Voice

Register: plain, confident, technical. Prefer actions such as “Connect”, “Open”, “Start”, and “Copy”. Avoid infrastructure implementation details in public copy. The product is presented as a hosted remote MCP workspace, not a source distribution.

Every screen must read as the same product if placed side by side.
