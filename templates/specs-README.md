# Specs

Every piece of work gets a folder here, written **before** any code.
This follows the AI-native SDLC way of working: each step writes a small file,
the next step reads it, and a human says yes before moving on.

```text
specs/
  001-login-page/
    intent.md   Step 1 - what and why, in the user's words
    spec.md     Step 2 - how it must behave
    plan.md     Step 3 - which files, what order, how we prove it works
  002-password-reset/
```

Bigger projects can group work by part: `specs/<part>/001-feature/`.
Small fixes may use a folder with only `plan.md`.

## Big ideas and Jira tickets

- **A big idea** (a whole app or module): `/sdlc:discover <idea>` has a planning talk and writes
  `specs/requirements/<name>.md`, with a numbered build order. Each step then becomes its own folder
  with `/sdlc:new-spec step N`. The document stays true: changes are noted under "Changes".
- **A Jira ticket:** `/sdlc:jira [KEY]` reads your assigned ticket (read only) and makes a folder
  like `specs/007-PAY-123-refund-button/`. The Jira site and project are saved in
  `.claude/sdlc-jira.json`.

Either way, every folder still gets its own intent, with deeper questions about that piece.

## The steps

| Step | File | Who writes | Who says yes |
|---|---|---|---|
| 1. Intent | intent.md | Claude asks questions, writes it in your words | You |
| 2. Spec | spec.md | Claude, after reading the code and current docs | You |
| 3. Plan | plan.md | Claude, in plan mode (read-only) | You change Status to `Approved` |
| 4. Build + test | code, and test output in plan.md | Claude | The hook allows code only while a plan is open |
| 5. Log | progress/log.md | Claude | — |

Commands: `/sdlc:discover` (a big idea), `/sdlc:jira` (a Jira ticket), `/sdlc:new-spec` (steps 1–2), `/sdlc:plan` (steps 3–4), `/sdlc:log-progress`, `/sdlc:status`.

## Status words

- intent.md and spec.md: `Draft` → `Approved`
- plan.md: `Draft` → `Approved` → `Built` → `Tested`

A plan is **open** while it is `Approved` or `Built`. Code folders can only change
while a plan is open. `Tested` closes it; new work needs a new plan.

Status moves one step at a time. Claude may set intent and spec to `Approved` after you
say yes in the chat. For plan.md, **only the user** sets `Approved`: you change the line by
hand, so a human always turns the key. Claude then moves it to `Built`, and to `Tested`
once you have tried it.

Suggested: one commit per spec, when its plan is `Tested`.
