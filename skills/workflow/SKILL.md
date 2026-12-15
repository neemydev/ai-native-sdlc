---
name: workflow
description: The sdlc workflow rules (intent → spec → plan → build → test → progress log). Use in any project that has a .claude/sdlc.json file whenever the user asks for a feature, a fix, a refactor or any code change, or asks what to do next. Explains the steps, who approves what, and which /sdlc command to run.
user-invocable: false
---

# The sdlc workflow

This project builds every change in small steps. Each step writes one file.
The user says yes before the next step starts. Code comes last.

```
intent.md → spec.md → plan.md → build → test → progress/log.md
```

## What to do when the user asks for a change

1. Check `specs/` for an open plan (Status `Approved` or `Built`) that covers this change.
   - **Yes:** build it, following that plan.
   - **No:** don't write code. Start new work with `/sdlc:new-spec <short idea>`.
     - A big idea (a whole app or module): suggest the user runs `/sdlc:discover <idea>` first.
       Then each step of its build order starts with `/sdlc:new-spec step N`.
     - A Jira ticket key (like `PAY-123`): use `/sdlc:jira <KEY>`. It is read only.
     For a tiny fix, a folder with only `plan.md` is fine. Still use `/sdlc:plan`.
2. One step at a time. Show each file and wait for the user's yes.
3. After building, run the tests and paste the real output into `plan.md`.
4. At the end of a session, offer `/sdlc:log-progress`.

## The commands

| Command | Steps | What it does |
|---|---|---|
| `/sdlc:setup` | once | Turns the workflow on in a project |
| `/sdlc:discover <idea \| file \| EPIC-KEY>` | 0 | Planning talk → `specs/requirements/<name>.md` with a build order |
| `/sdlc:new-spec <idea>` | 1–2 | Writes intent.md, then spec.md |
| `/sdlc:new-spec step N` | 1–2 | Same, for step N of a requirements document, with deeper questions |
| `/sdlc:jira [KEY]` | 1–2 | Reads a Jira ticket (read only), then the same as new-spec |
| `/sdlc:plan <folder>` | 3–4 | Writes plan.md in plan mode, then builds and tests it |
| `/sdlc:log-progress` | 5 | Adds an entry to progress/log.md |
| `/sdlc:status` | any | Shows where every spec stands |

## When a hook blocks you

A message starting with `Blocked by sdlc:` comes from the plan gate. Read it.
Don't try another way around it (another tool, a shell command, a different file name).
Tell the user, in plain words, what is missing and what the next step is.

## The rules

Read [rules.md](rules.md) before the first change in a session. It has the full list.
The short version:
- Start with intent, not code.
- Use current docs, not memory, for any library or outside service.
- Only the user sets a plan to `Approved`. Only the user edits `.claude/sdlc.json`.
- No "done" without real test output.
