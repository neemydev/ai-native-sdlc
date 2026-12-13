# sdlc — a spec-first workflow plugin for Claude Code

`sdlc` makes Claude Code work in small, checked steps, in any project:

```
intent → spec → plan → build → test → progress log
```

Each step writes one small file. You say yes before the next step starts.
**Claude can't touch your code until you have approved a plan.**

It follows stages 1–4 (Plan, Design, Build, Test) of Anthropic's course
[AI-native SDLC playbook](https://academy.claude.com/courses/ai-native-sdlc-playbook),
plus a progress log so each new session knows where the last one stopped.

> Not an official Anthropic product. A community plugin by [neemydev](https://github.com/neemydev).

## Why

Without it, every new project starts with "please follow a spec-first workflow…", and
Claude rebuilds the templates and rules from scratch each time. With it, you install once,
run one setup command per project, and the workflow is just there.

## Install

In Claude Code:

```
/plugin marketplace add neemydev/ai-native-sdlc
/plugin install sdlc@neemydev
```

The first line adds this GitHub repo as a plugin source. The second installs the plugin.

**Needs:** Claude Code, and `python3` (3.9 or newer) on your PATH for the hooks.
Tested on macOS and Linux. Windows is untested.

## Quick start

In your project:

| Command | What happens |
|---|---|
| `/sdlc:setup` | Turns the workflow on. Asks which folders hold code, your test command, and which docs to use. |
| `/sdlc:new-spec add a login page` | Claude asks a few questions and writes `intent.md`, then researches and writes `spec.md`. You approve each one. |
| `/sdlc:plan specs/001-login-page` | Claude plans in plan mode and writes `plan.md`. **You** change its Status to `Approved`. Then Claude builds, runs the tests and pastes the real output. |
| `/sdlc:log-progress` | Adds Done / Learned / Next to `progress/log.md`. |
| `/sdlc:status` | Shows where every spec stands and what to do next. |

You don't have to remind Claude about the workflow. When you ask for a change in a project
that is set up, Claude loads the workflow rules by itself.

## What setup adds to your project

```
.claude/sdlc.json        turns the workflow on; lists the code folders to guard
.claude/rules/sdlc.md    this project's facts: which docs, test command, code folders
specs/README.md          the steps and status words
progress/log.md          the progress log
```

Your `CLAUDE.md` is not touched. Commit these files so your team gets the same rules.

Each piece of work then gets a folder like `specs/001-login-page/` with
`intent.md`, `spec.md` and `plan.md`.

## The gate (what the hooks do)

The plugin has two hooks (small scripts Claude Code runs at certain moments).
Both do nothing in projects without `.claude/sdlc.json`.

**Plan gate** — runs before Claude creates or edits a file:
- Files in your code folders can only change while a plan is **open**
  (Status `Approved` or `Built`).
- Plan status moves one step at a time: `Draft → Approved → Built → Tested`.
  Only you can set `Approved`. Claude can do `Approved → Built` and `Built → Tested`.
- Only you can edit `.claude/sdlc.json`.

When it blocks, Claude sees a message like:

```
Blocked by sdlc: no open plan. Code in src/ needs a plan.md with Status Approved or Built
(plans found: 001-login-page=tested). Run /sdlc:new-spec or /sdlc:plan.
```

**Session note** — at the start of each session, Claude gets a short note: the workflow
rules, the open plan, and the "Next" lines from the progress log.

**Known limit:** the gate watches Claude's file tools, not shell commands. Claude could
still write a file with a shell command. The workflow rules tell it not to, but the hook
can't stop it.

## Turning it off

In one project: delete `.claude/sdlc.json`. Everywhere: `/plugin uninstall sdlc@neemydev`.

## Updating

```
/plugin marketplace update neemydev
```

Or turn on auto-update for the `neemydev` marketplace under `/plugin` → **Marketplaces**.
Changes are listed in [CHANGELOG.md](CHANGELOG.md).

## Working on this plugin

```bash
uv run pytest                      # all tests
claude plugin validate --strict .  # check the manifests
claude --plugin-dir .              # try it locally in a session
```

Design: [docs/design.md](docs/design.md). Build plan: [docs/plan.md](docs/plan.md).

## License

MIT. See [LICENSE](LICENSE).
