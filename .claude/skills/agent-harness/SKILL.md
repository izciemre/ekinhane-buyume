---
name: agent-harness
description: Research-first working discipline for the agent itself - verify before implementing, keep context focused, record durable instincts and decisions, gate risky operations. Use when a task depends on unfamiliar APIs or libraries, when a previous attempt failed on a wrong assumption, when setting up how this repo should be worked on, or when asked to "look it up first" rather than guess.
---

# Agent Harness

How to work, as opposed to what to build. Four disciplines: research first, keep context focused,
carry knowledge forward, and gate anything dangerous.

Source of the ideas: [affaan-m/ECC](https://github.com/affaan-m/ECC), an agent-harness
optimisation system built around skills, instincts, memory and security.

## 1. Research first

Never implement against a remembered API. Before writing code that touches an unfamiliar library,
framework version or external service:

1. Read the actual source in the repo, or the installed package, or the official docs.
2. Confirm the version in use - `packages.config` and the `.csproj` `<Reference>` entries decide
   which overloads exist here, not the latest documentation online.
3. State the two or three facts the implementation depends on, so a wrong one is visible before
   it becomes a bug.

If a fact cannot be verified, say which one and how you handled it. A confident guess dressed as
knowledge is the most expensive thing an agent produces.

## 2. Keep context focused

- Read the part of a file you need, not the whole file, when it is large.
- Never read vendored bundles (`bootstrap*.css`, `jquery*.js`, `*.min.*`, `*.map`) - they are
  thousands of lines of noise.
- Delegate a wide search to a subagent when only the conclusion matters; do the reasoning
  yourself when the details matter.
- Prefer a shell command that returns five lines over a tool call that returns five hundred.

## 3. Instincts and decisions

An instinct is a short, reusable rule learned from something that actually happened here.
Record it when a mistake would otherwise repeat, and only when it is specific enough to act on.

```markdown
- [2026-09-03] Content/*.min.css and *.map are vendor Bootstrap - never edit or audit them.
- [2026-09-03] This is .NET Framework 4.7.2 + MVC 5, not ASP.NET Core. No Program.cs, no DI
  container, no appsettings.json - configuration lives in Web.config.
```

Durable rules for the whole project belong in `CLAUDE.md` at the repo root. Session-scoped notes
belong in the scratchpad. Do not write instincts nobody will read, and do not let the list grow
past what fits on a screen - prune it.

## 4. Security gates

Stop and confirm before: deleting files that are not yours, rewriting git history, force-pushing,
touching `Web.config` secrets, installing global packages, or sending anything to an external
service. Read the target before overwriting it. Report what actually happened, including the
parts that failed.

## 5. Verification before completion

Done means checked. Before saying a task is complete:

- The build ran, or you state explicitly that it could not be run here and why.
- The change was exercised - a test, a request, a rendered page - or you say it was not.
- The diff was reread for anything you left half-done.

"Should work" is not a status. Either it was verified or it was not, and both are fine to report;
only pretending is not.

## Related skills

`superpowers-workflow` (the build loop), `project-memory` (what to carry across sessions),
`code-review` and `security-review` (the gates before shipping).
