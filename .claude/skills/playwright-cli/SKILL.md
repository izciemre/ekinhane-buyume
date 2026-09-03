---
name: playwright-cli
description: Drive a real browser from the shell with playwright-cli - navigate, click, fill, screenshot, read console and network, test flows, and verify UI changes. Token-efficient alternative to Playwright MCP. Use for browser automation, end-to-end checks, "open the site and look at it", screenshot capture, or debugging what a page actually does at runtime.
---

# Playwright CLI

`playwright-cli` is a command-line interface to Playwright built for coding agents. It costs far
fewer tokens than the MCP server because it does not push tool schemas and full accessibility
trees into context - you call concise commands and read short snapshots back.

Source: [`@playwright/cli` on npm](https://www.npmjs.com/package/@playwright/cli).

## Setup

```bash
npm install -g @playwright/cli@latest
playwright-cli --help          # the CLI documents itself; read this when unsure
playwright-cli install --skills   # optional: installs Playwright's own agent skills
```

Node 18+. Headless by default; add `--headed` to `open` to watch it.

## Core loop

Every command prints a snapshot of the resulting page state, including element refs (`e21`) that
the next command consumes.

```bash
playwright-cli open https://example.com        # start a session
playwright-cli snapshot                        # get refs for the elements on the page
playwright-cli click e21
playwright-cli fill e35 "hello@example.com" --submit
playwright-cli screenshot --filename=out.png --hires
playwright-cli close
```

Use `find <text>` or `find --regex <pattern>` to locate an element without dumping the whole
snapshot. Use `snapshot --depth=N` to keep large pages cheap.

## Command groups

| Group | Commands |
|---|---|
| Core | `open` `goto` `close` `snapshot` `find` `click` `dblclick` `fill` `type` `press` `hover` `select` `check` `uncheck` `upload` `drag` `drop` `eval` `resize` |
| Navigation | `go-back` `go-forward` `reload` |
| Capture | `screenshot [ref] [--filename] [--hires]` `pdf` |
| Tabs | `tab-list` `tab-new` `tab-close` `tab-select` |
| Storage | `state-save` `state-load` `cookie-*` `localstorage-*` `sessionstorage-*` |
| Network | `route` `route-list` `unroute` `requests` `request <index>` |
| DevTools | `console [min-level]` `run-code` `tracing-start/stop` `recording-start/stop` `video-*` `generate-locator` `highlight` |
| Sessions | `-s=<name>` prefix, `list`, `close-all`, `kill-all`, `show` (visual dashboard) |
| Emulation | `open --mobile` `open --device="iPhone 15"` `open --browser=chrome` `attach --cdp=chrome` |

Sessions keep cookies and storage between calls. Use `-s=<name>` to keep parallel work separate,
or export `PLAYWRIGHT_CLI_SESSION=<name>` for the whole agent run. `--persistent` writes the
profile to disk so it survives a browser restart.

## Verification recipes

**Responsive check**
```bash
for w in 390 768 1440; do
  playwright-cli resize $w 900
  playwright-cli screenshot --filename=.shots/$w.png
done
```

**Console and network errors**
```bash
playwright-cli console error
playwright-cli requests | grep -E " (4|5)[0-9]{2} "
```

**Keyboard path** - `press Tab` repeatedly and confirm from each snapshot that focus lands on
every interactive element in a sensible order and stays visible.

**Reduced motion** - `playwright-cli run-code` with `emulateMedia({ reducedMotion: 'reduce' })`,
then re-shoot and confirm nothing animates.

## Rules

- Always `close` (or `close-all`) when finished; a leaked browser process eats the sandbox.
- Never paste real credentials into commands. Use `state-load` with a saved state file.
- Screenshots go under a gitignored directory (`.shots/`, `.compare/`), never into the repo.
- If the CLI is not installed and cannot be installed, say so rather than pretending to have
  looked at the page.

## In this project

The app is ASP.NET MVC 5 on IIS Express, so a running instance is needed before any of this is
useful. Start it (Visual Studio, `iisexpress`, or a hosted deployment), note the port, then point
`playwright-cli open http://localhost:<port>` at it. On Linux CI there is no IIS - verify static
markup and CSS by rendering the built HTML, and skip the runtime checks with a note instead of
claiming they passed.
