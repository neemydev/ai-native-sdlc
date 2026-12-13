# Changelog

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
