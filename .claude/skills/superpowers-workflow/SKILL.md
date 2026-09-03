---
name: superpowers-workflow
description: A disciplined build methodology - brainstorm the spec, write a plan of bite-sized tasks, execute under red-green-refactor TDD, review between tasks, and finish the branch deliberately. Use when starting a non-trivial feature, when a request is vague, when work keeps sprawling, or when asked to "plan this properly" instead of jumping straight to code.
---

# Superpowers Workflow

The default failure mode of an agent is to start typing code before anyone has agreed what is
being built. This workflow puts three cheap steps in front of the expensive one.

Source of the method: [obra/superpowers](https://github.com/obra/superpowers).

## Philosophy

- Test-driven, always. Tests first, no exceptions.
- Systematic over ad-hoc: a process beats guessing.
- Complexity reduction is the primary goal, not a nice-to-have.
- Evidence over claims: verify before declaring success.

## The seven stages

### 1. Brainstorm - before any code
Ask what the user is actually trying to do. Explore alternatives out loud. Present the design in
chunks short enough to read, and get sign-off per chunk rather than on a wall of text. Save the
result as a short design note.

Stop asking once the answers stop changing the design.

### 2. Isolate the workspace
Work on a branch (this repo uses `claude/<topic>` branches). Verify a clean baseline first: the
solution builds and any existing tests pass *before* you change anything. A red baseline that you
inherit but do not notice will be blamed on your change.

### 3. Write the plan
Break the work into tasks of two to five minutes each. Every task states: exact file paths, the
change, and how to verify it. A plan is good when an enthusiastic junior with no context could
execute it without asking a question.

### 4. Execute
One task at a time, in order. Either run each task in a fresh subagent with a two-stage review
(spec compliance, then code quality), or execute in batches with a checkpoint back to the user
between them. Do not skip ahead to the interesting task.

### 5. Test-driven development
Strict RED-GREEN-REFACTOR:

1. Write the failing test.
2. **Watch it fail** - a test that has never failed proves nothing.
3. Write the minimum code to pass.
4. Watch it pass.
5. Refactor with the test green.
6. Commit.

Code written before its test gets deleted and rewritten test-first. YAGNI and DRY apply to the
implementation, not to the tests.

### 6. Review between tasks
Review the work against the plan, not against your memory of it. Report issues by severity;
critical issues block the next task. Use the `code-review` skill for the diff and
`security-review` when the change touches input, auth or configuration.

### 7. Finish the branch deliberately
Verify the full test suite, then present the options - merge, open a PR, keep the branch, or
discard - and clean up. Do not leave a half-finished branch as the final state without saying so.

## Systematic debugging (when something breaks)

1. **Reproduce** reliably. An intermittent bug you cannot trigger is not yet diagnosed.
2. **Isolate** - bisect the input, the commit or the code path until the smallest failing case
   remains.
3. **Find the root cause** - keep asking why one level below the symptom. "Added a null check"
   is a symptom fix; why was it null?
4. **Fix and verify** - the reproduction now passes, and a regression test locks it in.

"It works now" without knowing what was wrong means it is not fixed.

## In this project

.NET Framework 4.7.2 with MSBuild. There is no test project yet - if a task needs tests, adding a
test project is itself the first task of the plan, not something to skip because it is
inconvenient.
