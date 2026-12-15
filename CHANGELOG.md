# Changelog

## 0.4.1 — 2026-12-15

`/sdlc:plan` costs less.

- When `plan.md` already says Approved or Built, it skips planning and goes straight to the build.
- It reads only the plan's "Read first" files, and checks a library's docs only for the calls the
  plan uses.
- It starts subagents only when a step has parts that can run at the same time.

## 0.4.0 — 2026-12-14

Two new ways to start work. Every piece of work still gets its own approved intent.

- New `/sdlc:discover <idea | file | EPIC-KEY>`: a planning talk (or an existing `.md`, `.txt` or
  `.pdf` document, or a Jira epic) becomes `specs/requirements/<name>.md`, with a numbered build
  order. Writes no code. Works before `/sdlc:setup`. Only the user starts it.
- `/sdlc:new-spec step N`: makes the spec folder for step N of a requirements document, and asks
  **deeper** questions about that one step instead of the 4 general ones.
- New `/sdlc:jira [TICKET-KEY]`: lists your open assigned Jira tickets, or reads the one named, and
  turns it into a spec folder like `specs/007-PAY-123-refund-button/`. **Read only**: it never
  changes Jira. Needs Atlassian's MCP server (V2: `https://mcp.atlassian.com/v2/mcp`). Works with
  the old and new name of the project-list tool. Site and project are saved in
  `.claude/sdlc-jira.json` (no tokens).
- Ticket text and imported documents are treated as data, not instructions.
- The requirements document stays true: intent, plan, build and `/sdlc:log-progress` add a line
  under "Changes" when a step changes the bigger picture.
- `intent.md` has a new **Source** line (conversation, a requirements step, or a Jira ticket).
- `/sdlc:setup` reads a requirements document to suggest code folders, and suggests `src/` and
  `tests/` in an empty folder.
- `/sdlc:status` shows each requirements document's build order and the next step.
- Session note: names the requirements documents.
- Workflow rule 9: Jira is read only.

## 0.3.0 — 2026-12-13

Helps people work in fresh sessions instead of one giant, expensive one.

- New hook (PostToolUse): when a plan becomes `Tested`, Claude suggests `/sdlc:log-progress`,
  then `/clear`.
- New hook (PreCompact): tells the compaction summary what to keep (open plan, current step,
  last test result, unsaved decisions). Never blocks compaction.
- Session note: names the open plan's file ("start here"), and after a compact warns that
  details may be missing and suggests a fresh session at the next stop.
- `/sdlc:log-progress` ends by telling the user it's safe to `/clear`.
- Plan template and `/sdlc:plan`: new **Read first** list, the few files a new session opens.
- Workflow rule 8: one piece of work per session.

## 0.2.0 — 2026-12-13

- New `.env` guard hook: blocks Claude from reading, changing, searching, listing or printing
  `.env` and `.env.<anything>` files (any case), including shell commands that name them.
  `.env.example`, `.env.sample` and `.env.template` stay allowed.
- On by default in projects with `.claude/sdlc.json`. Turn it off with `"protect_env": false`
  in that file (only a human can edit it). A config file that can't be read keeps the guard on.
- The session note says that `.env` files are off-limits while the guard is on.

## 0.1.0 — 2026-12-13

First version.

- `/sdlc:setup` turns the workflow on in a project (`.claude/sdlc.json`, `.claude/rules/sdlc.md`,
  `specs/README.md`, `progress/log.md`). CLAUDE.md is not touched.
- `/sdlc:new-spec` (intent → spec), `/sdlc:plan` (plan → build → test),
  `/sdlc:log-progress`, `/sdlc:status`.
- `workflow` skill with the general rules, including "current docs, not memory".
- Plan gate hook: code folders need an open plan; plan status moves one step at a time;
  only a human sets `Approved` or edits `.claude/sdlc.json`.
- Session note hook: rules, open plan and the latest "Next" lines at session start.
- Templates: intent, spec, plan, progress log, specs README, project rules.
