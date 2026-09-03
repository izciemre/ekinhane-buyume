---
name: web-design-guidelines
description: Audit UI code against the Web Interface Guidelines - accessibility, keyboard support, forms, animation, layout, performance, theming. Use when asked to "review my UI", "check accessibility", "audit the design", "review UX", "is this a11y-correct", or before shipping a page or component.
---

# Web Design Guidelines

A UI audit pass. Fetch the canonical rules, read the target files, report violations in terse
`file:line` form. No rewriting unless the user asks for fixes.

Source of the method: [vercel-labs/agent-skills · web-design-guidelines](https://github.com/vercel-labs/agent-skills/tree/main/skills/web-design-guidelines),
rules from [vercel-labs/web-interface-guidelines](https://github.com/vercel-labs/web-interface-guidelines).

## Workflow

1. **Fetch fresh rules.** The guidelines change; do not audit from memory.

   ```
   https://raw.githubusercontent.com/vercel-labs/web-interface-guidelines/main/command.md
   ```

   Use WebFetch, or `curl -sS <url>` if WebFetch is unavailable. If the network is blocked,
   fall back to `reference/checklist.md` in this skill directory and say in the report that you
   used the offline snapshot.

2. **Pick the files.** If the user gave a file or glob, use it. Otherwise ask. In this repo the
   usual targets are:

   ```
   PortfolioProjectEmre/Views/**/*.cshtml
   PortfolioProjectEmre/Content/Site.css
   PortfolioProjectEmre/Scripts/*.js   (project scripts only, not vendor bundles)
   ```

   Never audit vendor files - `bootstrap*.css`, `jquery*.js`, `*.min.*`, `*.map`.

3. **Check every rule** against the code you actually read. A rule you cannot verify from the
   source (runtime performance, real contrast at render time) is reported as "needs a browser
   check", not as a pass - use the `playwright-cli` skill to verify those.

4. **Report.** One line per finding, most severe first:

   ```
   Views/Shared/_Layout.cshtml:42  MUST  Icon-only button has no accessible name - add aria-label
   Content/Site.css:118            MUST  transition: all - list the animated properties explicitly
   Views/Home/Contact.cshtml:27    SHOULD Input lacks autocomplete + inputmode
   ```

   Group by MUST / SHOULD / NEVER. End with a count. If nothing is wrong, say so in one line -
   do not invent findings.

5. **Fixes only on request.** If asked to fix, apply the smallest change per finding and re-run
   the audit.

## Razor / Bootstrap notes for this project

- Bootstrap ships focus styles; if `Site.css` overrides `outline`, a visible `:focus-visible`
  replacement is mandatory.
- `@Html.ActionLink` renders `<a>` - good. Anything navigating from a `<div onclick>` is a
  violation.
- Server-rendered validation (`@Html.ValidationMessageFor`) still needs the error to sit next to
  its field and focus to move to the first error on submit.
- `_Layout.cshtml` owns `<title>`, `lang`, viewport meta, `theme-color` and the skip link - check
  it once per audit even when the user pointed at a different view.
