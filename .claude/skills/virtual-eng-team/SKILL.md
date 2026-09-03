---
name: virtual-eng-team
description: Run a change through role-based passes - product, architecture, design, code review, QA in a real browser, security, and release - instead of one undifferentiated review. Use before shipping a feature, when asked for "a full review", when a solo developer wants a team's perspectives, or when a change is risky enough to deserve more than one angle.
---

# Virtual Engineering Team

One reviewer looking at a diff seven times sees the same thing seven times. Seven roles with
different questions see seven different things. Each pass below has its own question, its own
output, and its own stopping point.

Source of the idea: [garrytan/gstack](https://github.com/garrytan/gstack), which turns Claude
Code into a set of specialist roles driven by slash commands.

## The passes

Run the ones the change deserves. A CSS tweak needs design and QA; an auth change needs all seven.

### 1. Product
*Is this the right thing to build?* Who is it for, what do they do today instead, what is the
smallest version that delivers the value. Kill scope that nobody asked for. Output: a one-
paragraph statement of the problem and the cut.

### 2. Architecture
*Does the shape hold?* Where does the change live, what does it couple to, what happens when the
input doubles or the call fails. Name the alternative you rejected. Output: the decision and its
trade-off, one paragraph.

### 3. Design
*Does it look designed or generated?* Run the `frontend-design` checks - is there an actual
aesthetic decision, or three cards and a gradient. Then `web-design-guidelines` for the
accessibility and interaction rules. Output: findings as `file:line`.

### 4. Code review
*Is it correct?* Use the `code-review` skill: four angles, confidence-scored, only findings at
80+. Output: the numbered list, or one line saying it is clean.

### 5. QA in a real browser
*Does it work when a person uses it?* Use the `playwright-cli` skill against a running instance:
the happy path, one failure path, keyboard only, 390px and 1440px, console clean, no failed
requests. Output: what was exercised and what broke. Never report a browser pass you did not run.

### 6. Security
*What does an attacker do with this?* Use the `security-review` skill - OWASP categories plus the
ASP.NET MVC specifics (anti-forgery, over-posting, `@Html.Raw`, `Web.config`). Output: findings
with an exploitation scenario each, or an explicit "nothing reachable found".

### 7. Release
*Is it shippable?* Build clean, diff reread, commit messages meaningful, nothing secret or
generated committed, branch pushed, PR body describing the change and how it was verified.

## Rules

- Each pass reports its own findings; do not let a later pass quietly absorb an earlier one's.
- A pass that could not run says so. "QA: not run, no IIS in this environment" is a valid result;
  silently skipping it is not.
- Findings are fixed in severity order - security and correctness before design polish.
- Do not run all seven on a typo fix. Matching the ceremony to the change is part of the skill.
