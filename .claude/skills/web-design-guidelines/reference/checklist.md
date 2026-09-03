# Offline checklist (fallback only)

Condensed from the Web Interface Guidelines
(<https://github.com/vercel-labs/web-interface-guidelines>). Use only when the live fetch fails,
and say so in the report - the canonical list is longer and changes.

## Keyboard & focus
- Full keyboard support per the WAI-ARIA Authoring Practices.
- Visible, unobscured focus rings (`:focus-visible`, group with `:focus-within`). Sticky and
  fixed elements must never cover the focused element.
- Manage focus deliberately: trap in modals, move on open, return on close.
- Never `outline: none` without a visible replacement.

## Targets & input
- Hit target >= 24px, >= 44px on mobile; expand the hit area when the visual is smaller.
- Mobile `<input>` font-size >= 16px so iOS does not zoom.
- Never disable browser zoom (`user-scalable=no`, `maximum-scale=1`).
- `touch-action: manipulation` to kill the double-tap zoom delay.

## Forms
- Never block paste. Accept free text and validate after, do not block typing.
- Keep submit enabled until the request starts, then disable and show a spinner while keeping the
  original label.
- Enter submits a focused input; in a `<textarea>`, Cmd/Ctrl+Enter submits.
- Allow submitting an incomplete form so validation surfaces.
- Errors inline next to the field; on submit, focus the first error.
- Correct `type`, `inputmode`, `autocomplete` and a meaningful `name`.
- Disable spellcheck on emails, codes and usernames.
- Warn about unsaved changes before navigating away.
- Password managers and 2FA must work; allow pasting codes.
- Label and control share one hit target - no dead zones on checkboxes and radios.

## State & navigation
- URL reflects state: filters, tabs, pagination, expanded panels are deep-linkable.
- Back/forward restores scroll position.
- Navigation uses `<a>` so Cmd/Ctrl/middle click work. Never `<div onClick>` for navigation.

## Feedback
- Confirm destructive actions or give an Undo window.
- Toasts and inline validation use polite `aria-live`.
- Ellipsis for options that open a follow-up ("Rename...") and for loading states.

## Animation
- Honour `prefers-reduced-motion`.
- Prefer CSS > Web Animations API > JS libraries.
- Animate only compositor-friendly properties (`transform`, `opacity`). Never animate `top`,
  `left`, `width`, `height`.
- Never `transition: all` - list properties explicitly.
- Animations must be interruptible; autoplay only for muted, non-essential loops, with controls
  if longer than 5s.
- Correct `transform-origin`; SVG transforms on a `<g>` wrapper with `transform-box: fill-box`.

## Layout
- Deliberate alignment to a grid or baseline; optical adjustment of +/-1px where perception beats
  geometry.
- Verify mobile, laptop and ultra-wide (simulate ultra-wide at 50% zoom).
- Respect safe areas: `env(safe-area-inset-*)`.
- No unwanted scrollbars; fix overflows. Prefer flex/grid over JS measurement.

## Content & accessibility
- Inline help first, tooltips last.
- Skeletons mirror the final content so nothing shifts.
- `<title>` matches the current context; headings are hierarchical `<h1>`-`<h6>`; provide a
  "skip to content" link and `scroll-margin-top` on headings.
- Design the empty, sparse, dense and error states.
- Status is never conveyed by color alone; icons carry text labels or an accurate `aria-label`;
  decorative elements are `aria-hidden`.
- Prefer native semantics (`button`, `a`, `label`, `table`) before ARIA.
- `font-variant-numeric: tabular-nums` where numbers are compared.
- Locale-aware dates and numbers via `Intl.DateTimeFormat` / `Intl.NumberFormat`.
- Non-breaking spaces in `10&nbsp;MB`, shortcuts and brand names; `translate="no"` on brand names
  and code tokens.
- Text containers survive long content (`truncate`, `line-clamp`, `break-words`); flex children
  need `min-width: 0` to truncate.

## Performance
- Virtualize lists over ~50 items.
- Preload above-the-fold images, lazy-load the rest; explicit image dimensions to prevent CLS.
- `preconnect` to CDN domains; preload critical fonts with `font-display: swap`.
- Mutations (`POST`/`PATCH`/`DELETE`) target under 500ms.
- Track and minimise re-renders; profile with CPU and network throttling.

## Theming & design detail
- `color-scheme: dark` on `<html>` for dark themes; `<meta name="theme-color">` matches the page
  background; native `<select>` needs explicit `background-color` and `color`.
- Layered shadows (ambient + direct); semi-transparent borders for crisp edges.
- Nested radii are concentric: child radius <= parent radius.
- Tint borders, shadows and muted text toward the background hue.
- Meet contrast, preferring APCA over WCAG 2; increase contrast on `:hover`, `:active`, `:focus`.
- Charts use color-blind-safe palettes and are not color-only.
