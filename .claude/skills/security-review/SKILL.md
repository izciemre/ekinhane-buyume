---
name: security-review
description: Security-focused review of a diff or file set - injection, authn/authz, secrets, crypto, input validation, deserialization, XSS, insecure configuration - with false-positive filtering. Use for "security review", "is this safe", "check for vulnerabilities", or before shipping code that touches auth, user input, file paths or external requests.
---

# Security Review

A semantic security pass over changed code. It is not a pattern grep: the question is always
whether *this* code, in *this* context, is actually exploitable.

Source of the method: [anthropics/claude-code-security-review](https://github.com/anthropics/claude-code-security-review).

## Scope

Diff-aware by default:

```bash
git diff origin/master...HEAD --name-only
```

Review changed files plus whatever they call into that is needed to judge reachability. Say which
files you actually read.

## What to look for

- **Injection** - SQL, command, LDAP, XPath, NoSQL, XXE. Any string concatenation reaching an
  interpreter.
- **Authentication and authorization** - broken auth, privilege escalation, insecure direct
  object references, bypassable logic, session handling flaws.
- **Data exposure** - hardcoded secrets, credentials in config, sensitive values in logs or error
  pages, PII handling.
- **Cryptography** - weak or homegrown algorithms, ECB, static IVs, `Random` where
  `RandomNumberGenerator` is required, key material in source.
- **Input validation** - missing or wrong-order validation, path traversal, unbounded input.
- **Business logic** - race conditions, TOCTOU, replayable operations.
- **Configuration** - insecure defaults, missing security headers, permissive CORS, debug or
  trace left on, directory browsing.
- **Deserialization and code execution** - `BinaryFormatter`, `eval`-equivalents, unsafe type
  resolution.
- **XSS** - reflected, stored and DOM-based.
- **Supply chain** - unpinned or abandoned dependencies, typosquat-shaped package names.

## ASP.NET MVC 5 specifics for this repo

- `Web.config`: `<customErrors mode="On">`, `<compilation debug="false">` for release,
  `<httpCookies requireSSL="true" httpOnlyCookies="true">`, HSTS and
  `X-Content-Type-Options`/`X-Frame-Options`/CSP headers.
- `[ValidateAntiForgeryToken]` on POST actions; `[ValidateInput(false)]` is a red flag that needs
  an explicit justification.
- `@Html.Raw`, `HttpUtility.HtmlDecode` and `MvcHtmlString` - every use is an XSS candidate.
- Over-posting: mass assignment through model binding without a view model or `[Bind]`.
- `Server.MapPath` / `Path.Combine` with user-supplied segments - path traversal.
- Connection strings and SMTP credentials committed in `Web.config`.
- Open redirect in `returnUrl` handling - `Url.IsLocalUrl` must gate it.

## False-positive filtering

Before reporting, answer three questions for each finding. If any answer is no, drop it.

1. **Reachable?** Can untrusted input actually get here?
2. **Exploitable?** What concretely does an attacker gain - name the impact.
3. **Unmitigated?** Is there no framework protection, validation or encoding already in the path?

Do not report: theoretical issues in dead code, values that are developer-controlled only,
findings already handled by framework defaults, or "consider using a stronger algorithm" with no
attack behind it.

## Output

Per finding: severity (critical / high / medium / low), `file:line`, one sentence on the
vulnerability, one concrete exploitation scenario, and the minimal fix. Nothing found is a valid
and useful result - say so plainly.

Never write a working exploit into the repo. A description of the attack path is enough.
