---
name: image-to-code
description: Turn a screenshot, mockup, Figma export or design image into working markup and CSS, then verify the result against the source image pixel by pixel. Use when the user pastes or points at a design image and asks to build it, clone it, "make it look like this", or convert a screenshot to HTML/Razor/React.
---

# Image to Code

Building from an image fails in one specific way: the model invents details it cannot see and
declares victory without ever comparing the result to the source. This skill exists to close
that loop.

## Rules

1. **Read the image before writing anything.** Actually open it with the Read tool. Never build
   from the file name or from the user's description of it.
2. **Never invent what you cannot see.** Content below the fold, hover states, the second tab -
   if it is not in the image, ask or leave a clearly marked placeholder. Do not guess a brand
   colour from memory.
3. **Verify, do not assert.** The job is done when a screenshot of your build sits next to the
   source and the differences are ones you can name and justify.

## Workflow

### 1. Inventory the image
Write down, before coding:

- **Layout** - the grid, column count, container width, the alignment spine.
- **Type** - how many distinct sizes/weights; approximate px at the image's scale; serif vs sans;
  the tracking on headings and small caps.
- **Color** - sample the actual pixels. State them as hex. Note which colours repeat and which
  appear once.
- **Spacing** - measure the recurring gaps and infer the base unit (usually 4 or 8).
- **Detail** - radii, border weight and opacity, shadow softness and direction, icon style.
- **Unknowns** - list what the image does not show.

### 2. Structure before style
Write semantic markup first: headings in order, `<nav>`, `<main>`, lists that are lists, buttons
that are `<button>`, links that are `<a>`. Get the document right while it is still ugly.

### 3. Style with tokens
Declare the sampled values as custom properties once, then use them. No magic numbers scattered
through the rules.

### 4. Verify against the source

```bash
playwright-cli open http://localhost:PORT --headed=false
playwright-cli resize 1440 900
playwright-cli screenshot --filename=.compare/build.png --hires
```

Read `.compare/build.png` and the source side by side. Check in this order: layout and alignment,
type scale and weight, spacing rhythm, colour, then detail. Fix the largest deviation first and
re-shoot. Two or three rounds is normal; stop when the remaining differences are deliberate.

### 5. Report the deltas
List what differs and why - a font that is not available, a placeholder for unseen content, an
accessibility fix that overrides the design (contrast, hit target, focus ring). Never silently
ship a difference.

## Accessibility overrides the image

A mockup can be inaccessible; the build must not be. Raise contrast to meet the target, keep hit
targets at 24px+ (44px on mobile), keep a visible focus ring even if the design has none, and say
in the report that you did.

## In this project

Output goes to Razor views under `PortfolioProjectEmre/Views/`, with shared chrome in
`Views/Shared/_Layout.cshtml` and styles appended to `Content/Site.css` after the Bootstrap
bundle. Prefer Bootstrap 5 grid utilities for layout and custom CSS only for what the framework
does not give you - that keeps the diff readable and the page consistent with the rest of the site.

## Related skills

`playwright-cli` (capture and compare), `web-design-guidelines` (audit the result),
`frontend-design` (when the image is a starting point rather than a spec to match).
