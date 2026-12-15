---
name: plan
description: Make the build plan for an approved spec in plan mode (stage 3), then build and test it after the user approves the plan (stage 4). Use with a spec folder like specs/003-password-reset.
argument-hint: "<spec folder>"
---

# Plan, then build and test

Spec folder: $ARGUMENTS (if empty, use `/sdlc:status` to find the newest folder and ask the user)

Shortcut: if `plan.md` already says Status `Approved` or `Built`, skip sections 1–3 and go to section 4.

## 1. Check the earlier steps

- `intent.md` and `spec.md` in the folder must both say Status `Approved`.
  If not, stop and say which one is missing. (A tiny fix may have only `plan.md`; then skip this.)

## 2. Plan (stage 3) — in plan mode

Enter plan mode (read-only). Read the spec and the files the plan's "Read first" list names
(for a new plan: the files the change touches). Check a library's current docs only for the
calls the plan uses (see `.claude/rules/sdlc.md`).

Propose a plan with the sections of `${CLAUDE_PLUGIN_ROOT}/templates/plan.md`:
- **Read first**: the 3–6 files a fresh session must open to work on this plan
  (the spec, the main code files, the test file). This lets any later session start
  without re-reading the whole codebase.
- **Files that change**, **Order of work**, **Risks**.
- **Proof**: the exact test command, and a list of tests, each pointing to a requirement (R1, R2 …).
  Every plan has tests.
- Write it so someone who never saw this chat could build it.

Explain the plan in plain words so the user can question it. Change it until they agree.

## 3. Save the plan and hand over the key

After the user agrees, write `plan.md` in the folder with Status `Draft`.

Then tell the user: **"Please change the Status line in plan.md to `Approved` yourself.
Only you can do that. The code stays locked until you do."**
Never set it to `Approved` yourself. Wait until the file says `Approved`.

## 4. Build (stage 4)

- Follow the plan step by step. Explain each part briefly as you go.
- Don't start subagents unless a step has separate parts that can run at the same time.
- A bug fix starts with a test that fails, then passes.
- If the build has to differ from the plan, note it under "What changed from the plan, and why".
- If this spec came from a requirements document (`specs/requirements/`), and the plan, the build or the
  tests change its bigger picture (a feature, a tool, the build order), update that document in the
  same piece of work. Add a line under `## Changes`: the date, what changed, and why. Tell the user.

## 5. Test

- Run the test command from the plan. Paste the **real output** under "After building".
- Then set Status to `Built`.
- Ask the user to try it. Set Status to `Tested` only after they say it works.
  `Tested` closes the plan; new work needs a new plan.
- Never say "done" without showing passing test output.

## 6. Finish

When the plan is `Tested`:
- Give a ready-to-copy commit message (one commit for this spec). The user commits.
- Suggest `/sdlc:log-progress`, then `/clear` (or a new chat) before the next piece of work.
