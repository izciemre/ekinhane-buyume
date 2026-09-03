---
name: project-memory
description: Keep durable project knowledge across sessions - architecture decisions, gotchas, conventions and handoff notes - so a new session does not rediscover the same facts. Use when a session ends with something worth remembering, when starting work on an unfamiliar area, when the user says "remember this", or when setting up CLAUDE.md.
---

# Project Memory

Every session starts blank. Anything learned that is not written down is paid for again next
time. This skill decides what gets written and where.

Source of the idea: [thedotmack/claude-mem](https://github.com/thedotmack/claude-mem), which
automates the same thing with hooks and a searchable store.

## Where memory lives

| Layer | File | Contents | Lifetime |
|---|---|---|---|
| Project rules | `CLAUDE.md` (repo root) | Conventions, build commands, hard constraints, gotchas | Permanent, committed |
| Area rules | `CLAUDE.md` in a subdirectory | Rules that apply only to that folder | Permanent, committed |
| Decisions | `docs/decisions/NNN-title.md` | Why a choice was made and what was rejected | Permanent, committed |
| Session handoff | scratchpad note | What is in flight right now, next step | Until the work lands |

Committed memory is shared with everyone working in the repo, so it gets the same care as code:
accurate, short, and deleted when it stops being true.

## What is worth remembering

Write it down when:

- It cost time to discover (a build quirk, a non-obvious dependency, why a workaround exists).
- Getting it wrong causes a real failure (framework version, config location, deployment step).
- It is a convention a future change must follow.
- A decision has a rationale that the code alone does not show.

Do **not** write down: what the code already says plainly, one-off details of a finished task,
speculation about future work, or a running log of what you did. Memory is not a diary.

## CLAUDE.md shape

```markdown
# <Project>

## What this is
One paragraph. Stack, entry point, what it does.

## Build and run
The exact commands, including the ones that do not work here and why.

## Conventions
Naming, file layout, how new pages/controllers are added, style rules.

## Gotchas
The things that cost someone an hour.

## Do not touch
Vendored, generated or deployment-critical paths.
```

Keep it under ~100 lines. A file too long to reread is a file nobody rereads.

## Facts already established for this repo

Worth seeding into `CLAUDE.md` when one is created:

- ASP.NET MVC 5 on .NET Framework 4.7.2 (`TargetFrameworkVersion` v4.7.2, `System.Web.Mvc`
  5.2.9). Not ASP.NET Core - no `Program.cs`, no `appsettings.json`; config is `Web.config`.
- Views are Razor `.cshtml` under `PortfolioProjectEmre/Views`; shared chrome in
  `Views/Shared/_Layout.cshtml`.
- `PortfolioProjectEmre/Content/` is mostly vendored Bootstrap 5 (`bootstrap*.css`, `*.min.*`,
  `*.map`). Project styles go in `Content/Site.css` only.
- Packages come from `packages.config` (classic NuGet), not `PackageReference`.
- The solution builds with MSBuild on Windows; it does not build on a Linux container, so a
  session here verifies markup and CSS by reading, and says so rather than claiming a build passed.

## Handoff notes

When work is unfinished, end the session with four lines: what was done, what is in flight, the
exact next step, and anything the next session must not assume. Put it in the scratchpad, or in
the PR description if the work is on a branch.
