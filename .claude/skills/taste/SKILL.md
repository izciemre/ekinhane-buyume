---
name: taste
description: Reverse-engineer a website's design DNA. Given a URL, capture real DOM values and a screenshot, then produce {domain}.md and {domain}.json with concrete tokens (color, type, spacing, radii, shadows, grid) plus the trade-offs behind them. Use for "/taste <url>", "analyze the design of X", "extract design tokens from X", "I want my site to feel like X", or competitive design research.
---

# Taste - Design DNA Extractor

Tokens tell you *what*. Taste tells you *why*: why this white instead of a brand accent, why a
1px inset border instead of a drop shadow, why the breathing room lives inside sections instead
of between them. An agent with only tokens copies the stylesheet; an agent with taste makes the
right call on a page it has never seen.

Source of the method: [senlindesign/taste-skill](https://github.com/senlindesign/taste-skill).

## When to run

- `/taste <url>` or any URL mentioned together with design, typography, color, spacing or "feel".
- "What makes Stripe's site so good", "port this aesthetic to my project", "compare our look to
  <competitor>".

Do **not** run it for scraping data, summarising page content, or deployment questions.

## Prerequisite

A real browser. Prefer the `playwright-cli` skill:

```bash
npm install -g @playwright/cli@latest
playwright-cli open <url> --persistent=false
```

Playwright MCP works too. Use an isolated profile so a logged-in session does not swap the
marketing page for a dashboard. If no browser tool is available, stop and say so - do not guess
tokens from a WebFetch of the HTML.

## Pipeline

### Phase 0 - target
Normalise the URL (`linear.app` -> `https://linear.app`). Derive `{domain}` by stripping `www.`.
Name every output after it (`linear.app.md`), never a generic `taste.md`.

Ask once, in a single message, unless the user already said: **crawl scope** (this page only, or
2-3 linked pages) and **export target** (`CLAUDE.md`, `.cursor/rules/`, plain files, or skip).

### Phase 1 - capture
Open the page at 1440px wide, then again at 390px. For each:

```bash
playwright-cli goto <url>
playwright-cli screenshot --filename=.taste/{domain}-desktop.png --hires
playwright-cli eval "() => { /* collect computed styles */ }"
```

Collect from the live DOM, not from source CSS: background and surface colors, text colors,
font families with the weights actually rendered, the type scale in px, the spacing values that
repeat, border radii, box-shadows, border colors, transition timing and easing, container widths
and grid gaps.

### Phase 2 - Design Map
Write the measured values. Every entry is a real number or hex from the capture. Any value you
could not measure is omitted, never estimated.

### Phase 3 - Taste DNA
Three to four principles. Each one:

```
Principle: <one line, named and opinionated>
Trigger:   <the decision point where this applies>
Decision:  <what this site does>
Reason:    <why it works here>
Evidence:  <what in the capture proves it>
Trade-off: <what this choice gives up>
```

The Reason must be falsifiable from the Evidence. Ban the slop vocabulary: clean, modern,
sleek, user-friendly, minimalist, elegant. If a sentence would be true of any well-made site,
delete it.

### Phase 4 - output
Write `{domain}.md` (Design Map + Taste DNA) and `{domain}.json` (same data, machine-readable:
`{ colors, typography, spacing, radii, shadows, motion, grid, principles[] }`). Then append the
principles to the chosen export target if one was picked.

## Using the result here

Feed the JSON into the `design-md` skill to produce a `DESIGN.md` for this portfolio, then build
with `frontend-design` and audit with `web-design-guidelines`. Extract taste to *learn from* a
reference - do not clone a site's identity wholesale onto someone else's portfolio.
