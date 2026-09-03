---
name: code-review
description: Automated multi-agent code review of a diff, branch or pull request with confidence scoring to suppress false positives. Use for "review my code", "review this PR", "check my changes before I push", or before opening a pull request.
---

# Code Review

Review changes from several independent angles, score every finding for confidence, and report
only what survives. The point of the confidence gate is that a review full of nitpicks gets
ignored, and then the real bug ships with it.

Source of the method: [anthropics/claude-code · plugins/code-review](https://github.com/anthropics/claude-code/tree/main/plugins/code-review).

## Scope

Default target is the diff against the base branch:

```bash
git fetch origin master
git diff origin/master...HEAD
```

Skip the review and say why if the PR is closed, draft, or trivial (formatting only, generated
files, a version bump).

## Procedure

1. **Gather the project's own rules.** Read every `CLAUDE.md` that applies to the changed paths,
   plus `.editorconfig` and any linter config. Explicit project rules outrank personal taste.

2. **Summarise the change** in three lines: what it does, which files, what could break.

3. **Review from four angles**, independently, without letting one bias the next:
   - **Guideline compliance** - does the diff violate a rule stated in `CLAUDE.md` or config?
   - **Guideline compliance, second pass** - re-read looking for what the first pass rationalised.
   - **Bugs in the change** - null and boundary cases, error paths, resource cleanup, async and
     ordering, injection points, off-by-one, swallowed exceptions.
   - **History context** - `git log -p` and `git blame` on the touched lines. Was this code
     changed for a reason the diff is about to undo? Is there a fixed bug being reintroduced?

4. **Score each finding 0-100.**

   | Score | Meaning |
   |---|---|
   | 0 | False positive |
   | 25 | Might be real |
   | 50 | Real but minor |
   | 75 | Real and important |
   | 100 | Certain |

   **Report only >= 80.** Everything else is dropped silently.

5. **Drop these categories entirely:**
   - Pre-existing issues the diff did not introduce.
   - Things that look like a bug but are not, once you read the surrounding code.
   - Pedantic style nitpicks.
   - Anything a linter or compiler already catches.
   - General quality opinions not backed by a project rule.

## Output

```markdown
## Code review

Found 2 issues:

1. Null reference when `Request.Form["email"]` is absent (HomeController posts an unchecked value)

PortfolioProjectEmre/Controllers/HomeController.cs:48-52

2. Anti-forgery token missing on the contact POST (CLAUDE.md: "every POST validates the token")

PortfolioProjectEmre/Views/Home/Contact.cshtml:14-21
```

If nothing scores 80+, output exactly one line saying the review found no high-confidence issues.
Do not pad.

## Checks specific to this project

ASP.NET MVC 5 / .NET Framework 4.7.2:

- `[ValidateAntiForgeryToken]` on every state-changing POST action.
- Model binding: `[Bind(Include = ...)]` or a view model - never bind an entity straight from the
  form.
- `@Html.Raw` and `HttpUtility` usage - each one is a potential XSS site.
- `IDisposable` (`DbContext`, `SqlConnection`, `SmtpClient`) inside `using`.
- Anything blocking on `async` (`.Result`, `.Wait()`) in a request path.
- Secrets in `Web.config` that are about to be committed.

## Related skills

`security-review` for a dedicated vulnerability pass, `virtual-eng-team` when you want design,
QA and release perspectives as well.
