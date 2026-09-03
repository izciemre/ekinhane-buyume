---
name: design-md
description: Write or apply a DESIGN.md - a one-file design system spec (tokens, component rules, motion, accessibility gates) that a coding agent can build a whole UI from in one shot. Use for "create a DESIGN.md", "build me a page like Stripe/Linear/Apple", "give this project a design system", or when a UI needs to stay consistent across many pages.
---

# DESIGN.md

A `DESIGN.md` is the contract between design intent and generated code. Written once, it stops
every new page from drifting into a different aesthetic.

Source of the idea: the DESIGN.md collections at
[VoltAgent/awesome-design-md](https://github.com/VoltAgent/awesome-design-md) and
[VoltAgent/awesome-claude-design](https://github.com/VoltAgent/awesome-claude-design).

## Two modes

**Author mode** - the project has no spec. Produce `DESIGN.md` at the repo root.
**Apply mode** - `DESIGN.md` exists. Read it first, build strictly from it, and if a needed value
is missing, add it to the file rather than inventing it inline.

## Picking an archetype

Name the archetype out loud before writing tokens; it decides everything downstream.

| Archetype | Feel | Signals |
|---|---|---|
| Warm editorial | human, written | serif display, paper-toned ground, generous measure |
| Cold monochrome | precise, technical | near-black/white, one hairline border, tight grid |
| Premium fintech | trustworthy, dense | deep brand hue, layered shadows, tabular numerals |
| Extreme restraint | confident, product-first | huge type, enormous whitespace, near-zero chrome |
| AI-native / complex | dense, tool-like | dark surface stack, monospace accents, compact rows |
| Precision tooling | neutral, functional | 4px grid everywhere, muted palette, iconography |
| Dark content-first | immersive, media | black ground, saturated accent, imagery carries color |

Pick one and commit. A portfolio that is "a bit of each" reads as none of them.

## Template

```markdown
# DESIGN.md - <project>

## Intent
One paragraph: subject, audience, the single job of the site, the archetype, the signature element.

## Tokens
### Color        (4-6 roles with hex + where each is allowed)
### Typography   (display / body / utility faces, scale in px or rem, weights, line-heights, tracking)
### Space        (base unit and the ramp: 4 8 12 16 24 32 48 64 96)
### Radii        (concentric: child <= parent)
### Elevation    (ambient + direct shadow pairs, tinted toward the background hue)
### Motion       (durations, easing curves, what is allowed to animate)

## Components
Per component: anatomy, states (default / hover / focus-visible / active / disabled / loading /
empty / error), and one rule about what it must never do.

## Layout
Container widths, breakpoints, grid, vertical rhythm.

## Voice
Sentence case, active voice, button label = resulting toast, how errors read.

## Quality gates
Contrast target, visible focus, reduced motion, keyboard path, mobile down to 320px,
no layout shift.
```

## Rules

- Every token gets a role, not just a value. `--accent: #E2574C` is useless without "buttons and
  one link state only, never as a background".
- Values are decisions. If you cannot say why a number is what it is, it is a default - replace it.
- Keep it under ~200 lines. A spec nobody rereads is not a spec.
- After writing it, apply it to one real page before writing a second page. A spec never tested
  against code is fiction.

## In this project

Tokens become CSS custom properties at the top of
`PortfolioProjectEmre/Content/Site.css`, declared on `:root`, layered *after* Bootstrap in
`_Layout.cshtml` so they win. Map Bootstrap variables to the tokens rather than fighting the
framework selector by selector.

## Related skills

`taste` (mine a real site for the tokens), `frontend-design` (make the calls the spec records),
`web-design-guidelines` (verify the quality gates).
