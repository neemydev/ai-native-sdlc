<div align="center">

# sdlc

**Make Claude Code think before it codes.**

A Claude Code plugin that turns every change into small, approved steps:<br>
idea → spec → plan → code → tests → notes for next time.

[![Tests](https://github.com/neemydev/ai-native-sdlc/actions/workflows/test.yml/badge.svg)](https://github.com/neemydev/ai-native-sdlc/actions/workflows/test.yml)
[![Version](https://img.shields.io/badge/version-0.1.0-blue)](CHANGELOG.md)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

</div>

---

## The idea in 10 seconds

You ask Claude for a feature. Before it writes any code, it:

1. writes down **what you want and why**, and you check it;
2. writes down **how it must behave**, and you check it;
3. writes **a plan**, and **you** approve it.

Only then can it touch your code. When it says "done", it shows real test output.

**The key part:** Claude *cannot* approve its own plan. A small script blocks it.
A human always turns the key.

---

## Before and after

|  | Without `sdlc` | With `sdlc` |
|---|---|---|
| **Starting work** | Claude jumps straight into code | Claude asks what you want, then writes it down |
| **Big changes** | You find out what it did after it did it | You read and approve a plan first |
| **"It's done!"** | Maybe. Did it run the tests? | Real test output is pasted into the plan |
| **Next session** | "Where were we?" | A progress log says what's done and what's next |
| **New project** | You explain your workflow all over again | One command: `/sdlc:setup` |

---

## Install

Run these two lines inside Claude Code:

```
/plugin marketplace add neemydev/ai-native-sdlc
/plugin install sdlc@neemydev
```

The first line tells Claude Code where to find the plugin (this GitHub repo).
The second line installs it.

**You need:** Claude Code, and `python3` (version 3.9 or newer) for the safety scripts.
Tested on macOS and Linux. Windows is not tested yet.

---

## Quick start

Open your project in Claude Code and run:

```
/sdlc:setup
```

Claude asks three short questions: which folders hold your code, how you run your tests,
and which docs it should read. Then the workflow is on.

Now start your first feature:

```
/sdlc:new-spec add a login page
```

From here, Claude leads you through each step.

---

## How it works

```mermaid
flowchart LR
    A["1 · Intent<br/><i>what & why</i>"] --> B["2 · Spec<br/><i>how it behaves</i>"]
    B --> C["3 · Plan<br/><i>files, order, proof</i>"]
    C -->|"you approve"| D["4 · Build"]
    D --> E["5 · Test<br/><i>real output</i>"]
    E --> F["6 · Log<br/><i>notes for next time</i>"]
```

Each step writes one small file. You say yes before the next step starts.

| Step | Command | File it writes | Who says yes |
|---|---|---|---|
| 1. Intent | `/sdlc:new-spec <idea>` | `intent.md` | You |
| 2. Spec | (same command) | `spec.md` | You |
| 3. Plan | `/sdlc:plan <spec folder>` | `plan.md` | **You**, by editing the file |
| 4. Build | (same command) | your code | Only allowed while a plan is approved |
| 5. Test | (same command) | test output, pasted into `plan.md` | — |
| 6. Log | `/sdlc:log-progress` | `progress/log.md` | — |

Lost? Run `/sdlc:status`. It shows where every piece of work stands and what to run next.

You don't need to remind Claude about any of this. In a project that is set up,
Claude loads the workflow rules by itself when you ask for a change.

### Example: what a feature folder looks like

```
specs/
  001-login-page/
    intent.md   "Users should log in with email. Why: we need accounts before payments."
    spec.md     R1: wrong password shows an error. R2: 5 failed tries lock the account...
    plan.md     Status: Approved. Files: src/auth.py, tests/test_auth.py. Proof: ...
```

---

## The safety gate

Rules on paper are easy to forget. So the plugin adds two **hooks**
(small scripts that Claude Code runs at fixed moments).

### 1. The plan gate: runs before Claude creates or edits any file

- Your code folders can only change while a plan is **open**.
- A plan moves one step at a time:

  ```
  Draft  →  Approved  →  Built  →  Tested
          ↑
     only YOU can do this step
  ```

- "Open" means `Approved` or `Built`. Once a plan is `Tested`, it is closed, and new work needs a new plan.
- Only you can edit `.claude/sdlc.json`, the file that turns the gate on.

When the gate blocks something, Claude sees a clear message and knows what to do next:

```
Blocked by sdlc: no open plan. Code in src/ needs a plan.md with Status Approved or Built
(plans found: 001-login-page=tested). Run /sdlc:new-spec or /sdlc:plan.
```

### 2. The session note: runs when a session starts

Claude gets a short note: the rules, which plan is open, and the "Next" lines from your
progress log. So every session starts where the last one stopped.

> **Known limit:** the gate watches Claude's file tools, not shell commands.
> Claude could still write a file through a shell command. The workflow rules tell it
> not to, but the hook can't stop it.

---

## What setup adds to your project

```
.claude/sdlc.json        turns the workflow on, and lists the code folders to guard
.claude/rules/sdlc.md    your project's facts: test command, docs, code folders
specs/README.md          a short guide to the steps and status words
progress/log.md          the progress log
```

Your `CLAUDE.md` is **not** touched.
Commit these files, so everyone on your team gets the same workflow.

---

## FAQ

**Does it work with any language?**
Yes. The plugin only looks at file paths and plan files. It doesn't care what your code is written in.

**Does it slow down tiny fixes?**
A little, on purpose. For a small fix you can make a folder with only `plan.md`, and skip the intent and spec.

**What about projects where I don't want it?**
It does nothing there. The hooks only act in projects that have `.claude/sdlc.json`.

**Where do the ideas come from?**
From stages 1–4 (Plan, Design, Build, Test) of Anthropic's free course,
[AI-native SDLC playbook](https://academy.claude.com/courses/ai-native-sdlc-playbook).
The progress log is an extra.

---

## Turning it off

- **In one project:** delete `.claude/sdlc.json`.
- **Everywhere:** run `/plugin uninstall sdlc@neemydev`.

## Updating

```
/plugin marketplace update neemydev
```

Or turn on auto-update: `/plugin` → **Marketplaces** → `neemydev`.
What changed in each version: [CHANGELOG.md](CHANGELOG.md).

---

## Working on this plugin

```bash
uv run pytest                      # run all tests
claude plugin validate --strict .  # check the plugin files
claude --plugin-dir .              # try your local copy in a session
```

How it was designed: [docs/design.md](docs/design.md). How it was built: [docs/plan.md](docs/plan.md).

Issues and pull requests are welcome.

## License

MIT. See [LICENSE](LICENSE).

---

<div align="center">
<sub>Not an official Anthropic product. A community plugin by <a href="https://github.com/neemydev">neemydev</a>.</sub>
</div>
