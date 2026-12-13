# Changelog

## 0.1.0 — unreleased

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
