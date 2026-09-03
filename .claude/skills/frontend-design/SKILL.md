---
name: frontend-design
description: Distinctive, intentional visual design for new UI or a redesign - aesthetic direction, type pairing, palette, motion, and copy that does not read as a templated default. Use when building or reshaping a page, hero, landing page, component or layout, when a design "looks AI-generated", or when asked to make something look better, more premium, more unique.
---

# Frontend Design

Work like the design lead of a small studio whose reputation is that no two clients get the
same-looking site. The brief has already rejected templated proposals. Make deliberate,
opinionated choices, and take one real aesthetic risk you can defend.

Source of the method: [anthropics/skills · frontend-design](https://github.com/anthropics/skills/tree/main/skills/frontend-design).

## 1. Pin the subject before designing

If the brief does not say what the product is, decide it yourself and say so: name the concrete
subject, its audience, and the single job of the page. Distinctive choices come from the
subject's own world - its materials, instruments, vocabulary, artifacts. Build with the real
content, not `Lorem ipsum` and three identical feature cards.

For this repository the subject is a personal portfolio (ASP.NET MVC 5 + Razor + Bootstrap 5,
views in `PortfolioProjectEmre/Views`, styles in `PortfolioProjectEmre/Content/Site.css`).
"Portfolio" is not a subject - *whose* portfolio, for *which* audience, hiring for *what*, is.

## 2. Avoid the three defaults

Current AI-generated design clusters around three looks. Recognise them and do not drift into
one unless the brief explicitly asks for it:

1. Warm cream background (~`#F4F1EA`), high-contrast serif display, terracotta accent.
2. Near-black background with a single acid-green or vermilion accent.
3. Broadsheet layout: hairline rules, zero border-radius, dense newspaper columns.

Where the brief pins a direction, follow it exactly. Where it leaves an axis free, do not spend
that freedom on a default.

## 3. Two passes: plan, critique, then build

**Pass 1 - compact token plan.** Before any code, write:

- **Color** - 4-6 named hex values with roles (`--ink`, `--paper`, `--accent`, ...).
- **Type** - 2+ roles: a characterful display face used with restraint, a complementary body
  face, and a utility face for captions/data if needed. Never default to Arial/Inter/Roboto
  without a reason.
- **Layout** - one-sentence concept plus an ASCII wireframe. Compare two options.
- **Signature** - the single element this page is remembered by.

**Pass 2 - critique the plan against the brief.** For each part ask: would I produce this for
any similar prompt? If yes, revise it and state what changed and why. Only then write code, and
derive every color and type value from the revised plan.

Do most of this iteration in thinking. Show the user ideas once you are confident they will
land.

## 4. Principles while building

- **The hero is a thesis.** Open with the most characteristic thing in the subject's world -
  headline, image, animation, live demo, an interactive moment. A big number + small label +
  supporting stats + gradient accent is the template answer; use it only if it is genuinely best.
- **Typography carries the personality.** Set a real type scale with intentional weights, widths
  and spacing. The type treatment is part of the design, not a neutral delivery vehicle.
- **Structure is information.** Eyebrows, dividers, numbering (01 / 02 / 03) must encode
  something true. Numbered markers belong on an actual sequence, not on three unrelated cards.
- **Motion, deliberately.** One orchestrated page-load or scroll moment beats scattered
  micro-interactions. Excess animation is itself a tell that a machine made it.
- **Match complexity to the vision.** Maximalist directions need elaborate execution; minimal
  ones need precision in spacing, type and detail.
- **Watch CSS specificity.** Type-based selectors (`.section`) and element-based ones (`.cta`)
  cancel each other out easily, most often on section padding/margins. In this project that means
  being careful about what overrides Bootstrap and what `Site.css` re-declares.

## 5. Restraint and self-critique

Spend boldness in one place: let the signature element be the memorable thing and keep
everything around it quiet. Cut decoration that does not serve the brief. Chanel's rule - before
leaving the house, remove one accessory.

Build to a quality floor without announcing it: responsive to mobile, visible keyboard focus,
`prefers-reduced-motion` respected. Screenshot your own work and critique it (see the
`playwright-cli` skill) - a picture is worth a thousand tokens.

Not taking a risk is itself a risk.

## 6. Copy is design material

- Write from the user's side of the screen. People manage notifications, not webhook config.
- Active voice, exact outcomes: "Save changes", not "Submit". An action keeps its name through
  the whole flow - a "Publish" button produces a "Published" toast.
- Errors explain what happened and how to fix it. They do not apologise and are never vague.
- Empty states are invitations to act, not decoration.
- Sentence case, plain verbs, no filler. Each element does exactly one job.

## Related skills

`taste` (extract a reference site's design DNA), `design-md` (write the DESIGN.md spec first),
`web-design-guidelines` (audit the result), `image-to-code` (build from a mockup).
