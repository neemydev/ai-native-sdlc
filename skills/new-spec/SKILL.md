---
name: new-spec
description: Start new work in the sdlc workflow. Writes intent.md (what and why, in the user's words), then spec.md (how it must behave), each approved by the user. Stages 1–2. No code. With "step N", starts from step N of an approved requirements document (specs/requirements/) and asks deeper questions about that step.
argument-hint: "<short idea | step N>"
---

# New spec: intent, then spec

The user wants: $ARGUMENTS

If `.claude/sdlc.json` is missing, say the workflow isn't set up here and suggest `/sdlc:setup`. Stop.

If the argument is `step N` (or `<name> step N`), go to **"Starting from a step"** at the end.
Otherwise, follow sections 1 to 4.

## 1. Make the folder

- Look in `specs/`. If it has group folders (like `specs/web/001-…`), ask which group this belongs to.
  `specs/requirements/` is not a group folder; skip it.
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

## Starting from a step

The user wants step N of a requirements document.

1. **Find the document.** Look in `specs/requirements/`.
   - None there: say so and suggest `/sdlc:discover`. Stop.
   - More than one, and no name given: ask which one.
2. **Check it.**
   - Status is still `Draft`: stop. Say to finish and approve it with `/sdlc:discover` first.
   - Step N is not in its build order: stop, and list the steps that exist.
   - Step N already has a spec folder (its "Spec folder" cell is filled in): say so, and offer to
     continue in that folder. Never make a second folder for the same step.
     Continuing means: pick up at the first file in that folder that is missing or not `Approved`.
     Never overwrite an `Approved` file. If `plan.md` already exists, point to `/sdlc:plan <folder>` instead.
3. **Jira key?** If the step has a key in its Jira column, follow
   `${CLAUDE_PLUGIN_ROOT}/skills/jira/connect.md`, then read that ticket too.
4. **Make the folder** as in section 1. Use the step's name for the short name.
   With a Jira key, put the key after the number: `specs/007-PAY-123-refund-button/`.
   Write the folder name into the step's "Spec folder" cell.
5. **Intent:** follow `${CLAUDE_PLUGIN_ROOT}/skills/new-spec/deep-intent.md` instead of section 2.
   The source is step N of the document (and its ticket, if it has one).
6. Then do section 3 (Spec) and section 4 (Stop) as usual.
