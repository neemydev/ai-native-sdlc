---
name: new-spec
description: Start new work in the sdlc workflow. Writes intent.md (what and why, in the user's words), then spec.md (how it must behave), each approved by the user. Stages 1–2. No code.
argument-hint: "<short idea>"
---

# New spec: intent, then spec

The user wants: $ARGUMENTS

If `.claude/sdlc.json` is missing, say the workflow isn't set up here and suggest `/sdlc:setup`. Stop.

## 1. Make the folder

- Look in `specs/`. If it has group folders (like `specs/web/001-…`), ask which group this belongs to.
- Pick the next number (`001`, `002`, …) and a short name in lowercase with dashes,
  for example `specs/003-password-reset/`. Tell the user the name.

## 2. Intent (stage 1)

Ask a few short questions, **one at a time**, like a good analyst:
1. What is the problem today?
2. When it's done, what can someone do? (the outcome)
3. Who does it affect: which people, which parts of the system?
4. Any limits: time, cost, tools to use or avoid?

Read `${CLAUDE_PLUGIN_ROOT}/templates/intent.md` and write `intent.md` in the folder.
Use the user's own words. No technical design. Status `Draft`.

Show it. Ask: "Is this right?" Change it until they say yes.
Then set its Status to `Approved`.

## 3. Spec (stage 2)

Research first:
- Read the code this change will touch.
- Read the **current docs** for every library or service involved. Use the docs listed in
  `.claude/rules/sdlc.md` (a docs server, a skill or a website). Not memory.

Read `${CLAUDE_PLUGIN_ROOT}/templates/spec.md` and write `spec.md` in the folder:
- Number the requirements R1, R2, …
- Put the doc links under "Sources".
- Put anything risky or unclear under "Concerns".
- Status `Draft`.

Explain it in plain words. Discuss. Set Status to `Approved` only after the user says yes.

## 4. Stop

Do **not** write any code. The next step is `/sdlc:plan <folder>`.
