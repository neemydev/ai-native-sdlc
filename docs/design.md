# Design: `sdlc` — a Claude Code plugin for the AI-native SDLC workflow

**Status:** Approved
**Date:** 2026-12-13
**Owner:** neemydev
**Repo (to create):** `github.com/neemydev/ai-native-sdlc` (public)

---

## 1. Intent — what and why

**The problem.** In every new project, the owner has to tell Claude: "use Anthropic's
AI-native SDLC playbook". Claude then searches the web, writes notes into CLAUDE.md
or memory, and rebuilds the same templates, commands and hooks. This is slow, and
the result is a bit different each time.

**What we want.** One public plugin on GitHub. Anyone can install it with two commands.
After a one-time setup in a project, Claude follows the workflow there by itself:

```
intent → spec → plan → build → test → progress log
```

Each step writes a small file. A human says yes before the next step starts.
Code cannot be written until a human has approved a plan.

**Who it is for.** First the owner (all future projects). Then anyone on GitHub who
wants this workflow without setting it up by hand.

**Where it comes from.** The `livekit-voice-agent` repo already works this way:
`specs/` folders, templates, `/new-spec`, `/plan`, `/log-progress`, and the
`spec_gate.py` hook. This plugin is that same idea, made generic. The steps follow
Anthropic's course "AI-native SDLC playbook"
(https://academy.claude.com/courses/ai-native-sdlc-playbook), stages 1–4.

## 2. Goals, non-goals, anti-goals

**Goals (version 1)**
- G1. Install from GitHub: `/plugin marketplace add neemydev/ai-native-sdlc`, then
  `/plugin install sdlc@neemydev`.
- G2. One setup command turns the workflow on in a project.
- G3. Stages 1–4 of the playbook (Plan, Design, Build, Test) plus a progress log.
- G4. A hard gate: no edits to code folders unless a plan is `Approved` or `Built`.
- G5. Only a human can set a plan to `Approved`.
- G6. A new session knows where the work stands without being told.
- G7. Works for any kind of project and any language (not tied to Python or LiveKit).

**Non-goals (not in version 1)**
- Stage 5 (Deploy: REVIEW.md, PR review, CI/CD gates) and stage 6 (Maintain: metrics).
  They can come in a later version.
- The `.env` secret blocker. Useful, but not part of this workflow.
- Learning-only parts of the old repo: glossary, course tracker, `/lesson`, the
  "instructor" voice.
- Watching shell commands. The gate checks Claude's file tools only (same as today).
- Windows support. Hooks need `python3`; Windows is untested in v1.
- Later: version 0.4.0 adds big-idea planning (`/sdlc:discover`) and Jira tickets (`/sdlc:jira`).
  Design: [docs/superpowers/specs/2026-12-14-discover-and-jira-design.md](superpowers/specs/2026-12-14-discover-and-jira-design.md).

**Anti-goals (would make it a failure even if it works)**
- It changes or blocks anything in a project that never ran setup.
- It gets in the way so much that people turn it off (too many questions, slow hooks,
  unclear block messages).
- It looks like an official Anthropic product. It is not, and the README says so.

## 3. Constraints

- Packaged as a Claude Code **plugin** (skills + hooks + templates in one bundle).
  A skill alone cannot carry hooks.
- A plugin **cannot** ship a CLAUDE.md or `.claude/rules/` file that loads by itself
  (docs: code.claude.com/docs/en/plugins/components.md). Its only always-on channel is a
  hook that prints text (SessionStart). Rules for one project must be written into that
  project (setup does this).
- Hooks use Python 3 standard library only (no packages to install). They must be fast
  (well under 1 second) and must exit 0 (allow) when anything is unclear or broken
  outside an opted-in project.
- After install, plugin hooks run in **every** project on the machine. So each hook first
  checks for the opt-in file and does nothing when it is missing.
- Skill files stay under 500 lines; longer material goes in extra files next to them.
- Public repo: no secrets, MIT licence, clean history.
- The owner commits and pushes, not Claude.

## 4. Approaches considered

| | Approach | Trade-off |
|---|---|---|
| **A (picked)** | Plugin with skills, hooks and templates | Most work. Rules are enforced, one install covers every project, updates reach everyone. |
| B | Skills only, no hooks | Simpler. But nothing stops Claude from skipping the plan, which breaks the core promise. |
| C | A folder people copy into each project | No plugin to learn. But every project has its own copy; fixes never spread. This is the pain we want to remove. |

The owner picked **A**.

## 5. The design

### 5.1 Names

| Thing | Name | Why |
|---|---|---|
| GitHub repo | `ai-native-sdlc` | Says what it is. Easy to find. |
| Marketplace | `neemydev` | Room for more plugins later. |
| Plugin | `sdlc` | Short, so commands stay short: `/sdlc:plan`. |

### 5.2 Repo layout

One repo is both the marketplace and the plugin.

```
ai-native-sdlc/
├── .claude-plugin/
│   ├── plugin.json            name "sdlc", version, description, author, licence
│   └── marketplace.json       name "neemydev", one plugin: { name "sdlc", source "./" }
├── skills/
│   ├── workflow/              Claude loads this by itself (the rules)
│   │   ├── SKILL.md
│   │   └── rules.md           the full general rules (read when needed)
│   ├── setup/SKILL.md         /sdlc:setup
│   ├── new-spec/SKILL.md      /sdlc:new-spec   (stages 1–2)
│   ├── plan/SKILL.md          /sdlc:plan       (stages 3–4)
│   ├── log-progress/SKILL.md  /sdlc:log-progress
│   └── status/SKILL.md        /sdlc:status
├── templates/
│   ├── intent.md
│   ├── spec.md
│   ├── plan.md
│   ├── progress-log.md
│   ├── specs-README.md        explains the workflow inside the user's project
│   └── project-rules.md       setup fills it in → the project's .claude/rules/sdlc.md
├── hooks/
│   └── hooks.json
├── scripts/
│   ├── sdlc_common.py         shared: find project, read config, read status lines
│   ├── spec_gate.py           PreToolUse: the code gate + "only a human approves"
│   └── session_status.py      SessionStart: short "where we are" note
├── tests/                     pytest tests for the scripts
├── docs/design.md             this file
├── README.md                  what it is, install, quick start, "not official"
├── CHANGELOG.md
└── LICENSE                    MIT
```

### 5.3 What the user's project looks like after setup

```
my-project/
├── .claude/
│   ├── sdlc.json              opt-in file + settings (committed)
│   └── rules/sdlc.md          this project's own rules (committed, loads every session)
├── CLAUDE.md                  NOT touched by the plugin
├── specs/
│   ├── README.md              the steps and status words
│   └── 001-login-page/
│       ├── intent.md
│       ├── spec.md
│       └── plan.md
└── progress/
    └── log.md
```

`.claude/sdlc.json`:

```json
{
  "version": 1,
  "code_paths": ["src/", "tests/"]
}
```

- **The file existing = the workflow is on.** No file = every hook does nothing.
- `code_paths`: folders that need an open plan before Claude edits them. Setup looks at
  the project, suggests folders, and the user confirms.
- Files outside `code_paths` (specs, progress, docs, README, CLAUDE.md) are never blocked.
- Once it exists, only the human edits `sdlc.json` (the hook blocks Claude). Otherwise
  Claude could empty `code_paths` and switch the gate off.

**Where rules live — three layers**

| Layer | Where | What | Always in front of Claude? |
|---|---|---|---|
| 1. General rules | plugin: `skills/workflow/rules.md` | Rules for every project (list in 5.6) | No — read when the skill loads |
| 2. Session note | plugin: `session_status.py` (SessionStart hook) | The 4–5 most important rules + where work stands | Yes, every session |
| 3. Project rules | project: `.claude/rules/sdlc.md` | This project's facts: which docs to use, test command, code folders | Yes, Claude Code loads it every session |

Why: layer 3 is a **copy** made at setup, so it stays small and holds only the project's own
facts. General rules stay in the plugin, so a fix reaches everyone when they update.

Example layer 3 for the LiveKit repo:
```markdown
# Project rules (sdlc)
- Docs: use the `livekit-docs` MCP server and the `livekit-agents` skill. Not memory.
- Tests: `uv run pytest`
- Code folders (guarded by the plan gate): agents/
```

**Bigger projects with several parts** (like the old repo's four agents) can group specs:
`specs/<part>/001-feature/`. In v1 the gate is project-wide: an open plan anywhere in
`specs/` opens all `code_paths`. Matching a part's specs to its own code folder is left
for a later version.

### 5.4 The steps and gates (same as the old repo)

| Step | File | Who writes | Gate |
|---|---|---|---|
| 1. Intent | `intent.md` | Claude asks questions, drafts in the user's words | User approves |
| 2. Spec | `spec.md` | Claude, after reading the code and docs | User approves |
| 3. Plan | `plan.md` | Claude, in plan mode (read-only) | **User sets `Approved` by hand** |
| 4. Build + test | code + test output in `plan.md` | Claude | Hook allows code only while plan is open |
| 5. Log | `progress/log.md` | Claude | — |

**Status words**
- `intent.md`, `spec.md`: `Draft` → `Approved` (Claude may set it after the user says yes in chat).
- `plan.md`: `Draft` → `Approved` → `Built` → `Tested`.
  - Open (code allowed): `Approved`, `Built`.
  - `Tested` closes it. New work needs a new plan.
  - Each file has one line like `**Status:** Draft`. The hooks read that line loosely
    (any bold/colon/case spelling, as the old `spec_gate.py` regex does).
  - Moves are one step at a time, in order. Claude may only do `Approved → Built` and
    `Built → Tested`. Only the human does `Draft → Approved`. The hook enforces this (5.7).

### 5.5 Templates

Generic versions of the old repo's templates, aligned with the course.

- **intent.md**: Status, Author, Date. Sections: Problem, What I want (outcome),
  Who it affects (users and systems), Limits (constraints), Open questions.
  No technical design. Written in the user's words.
- **spec.md**: Status, Date, Built from. Sections: Requirements (numbered R1, R2, …),
  Example (a sample run or conversation), Design (parts and choices, with why),
  How each limit is met, Out of scope, Sources (docs read, with links), Concerns
  (anything risky or that conflicts with the intent).
- **plan.md**: Status, Date, Built from. Sections: Files that change, Order of work,
  Risks, Proof (exact test command + list of tests, written so someone who never saw
  the chat could build from it), After building (real test output, what changed from
  the plan and why).
- **progress-log.md**: header, then entries newest-first: **Done**, **Learned**, **Next**.

The old repo's LiveKit-only parts ("Parts we will use: STT/LLM/TTS", "What I want to
learn", "Course lesson") are removed.

### 5.6 Skills

All skills are written in plain, short language. They read templates from the plugin
folder (`${CLAUDE_PLUGIN_ROOT}/templates/...`) and copy them into the project.

**`workflow`** (Claude loads it by itself; not a command)
- Description makes Claude load it when the project has `.claude/sdlc.json` and the user
  asks for a feature, a fix or any code change.
- Body: the rules in short, a link to `rules.md`, and which command to run next.
- `rules.md` (general rules, every project):
  1. Start with intent, not code. One step at a time; a human says yes at each gate.
  2. **Current docs, not memory.** Before writing code that uses a library, framework or
     outside service, read its current docs: a docs MCP server or skill if the project has
     one, else the official site; check the installed version. Put links in the spec's Sources.
  3. Never set a plan to `Approved`. Never edit `.claude/sdlc.json`. Never write files with
     shell commands to get around the gate.
  4. Proof before "done": run the tests, show the real output. A bug fix starts with a
     failing test.
  5. If the build departs from the plan, update `plan.md` ("What changed and why").
  6. When Claude makes the same mistake twice, suggest a line for `.claude/rules/sdlc.md`.
  7. Suggest one commit per spec when its plan is `Tested`. The human commits.
- This is what removes "please use the SDLC workflow" from every session.

**`/sdlc:setup`**
1. If `.claude/sdlc.json` exists, say so and offer to re-check settings only.
2. Look at the project (top folders, language files) and suggest `code_paths`. Ask the
   user to confirm or change.
3. Ask, one at a time: the test command, and which docs matter (docs MCP servers or
   skills already set up, key libraries and their doc sites). Suggest answers from what
   it finds (`.mcp.json`, package files).
4. Create `.claude/sdlc.json`, `.claude/rules/sdlc.md` (from `templates/project-rules.md`),
   `specs/README.md`, `progress/log.md`. Only files that do not exist yet; never overwrite.
   CLAUDE.md is not touched.
5. Show what was created and suggest the user commits it.
6. Re-run on a set-up project: show the settings and tell the user what to change by hand
   (Claude cannot edit `sdlc.json` once it exists).

**`/sdlc:new-spec <short idea>`** (stages 1–2)
1. If setup has not run, say so and offer `/sdlc:setup`.
2. Pick the next number (`001`, `002`, …) and a short dashed name. Ask about grouping
   only if `specs/` already has group folders.
3. Ask a few questions, one at a time: problem, outcome, who it affects, limits.
4. Write `intent.md` from the template, Status `Draft`. Show it. Set `Approved` only after
   the user says yes.
5. Research: read the relevant code, and the project's docs or tools (for example an MCP
   docs server if the project has one). Write `spec.md`, Status `Draft`. Put links under
   Sources and anything unclear under Concerns. Set `Approved` only after the user says yes.
6. No code. Next step: `/sdlc:plan <folder>`.

**`/sdlc:plan <folder>`** (stages 3–4)
1. Check `intent.md` and `spec.md` say `Approved`. If not, stop and say why.
2. Enter plan mode. Read the spec and the code. Propose the plan in the template's
   sections. Every plan has tests and the exact test command.
3. After the user agrees, write `plan.md` with Status `Draft` and ask the **user** to change
   the line to `Approved`. (The hook blocks Claude from doing it.)
4. Build step by step. Bug fixes start with a failing test.
5. Run the tests. Paste the real output under "After building". Set Status to `Built`.
6. Set `Tested` only after the user has tried it and says it is good.
7. Give a ready-to-copy commit message. Suggest one commit per spec.

**`/sdlc:log-progress [note]`**
- Add an entry at the top of `progress/log.md`: date + title, **Done**, **Learned**, **Next**.
  Based on this session. Update any spec status lines that changed.

**`/sdlc:status`**
- List every spec folder with the status of its intent, spec and plan, mark the open plan,
  and show the "Next" lines of the newest progress entry. Suggest the next command.

### 5.7 Hooks

`hooks/hooks.json` registers two scripts. Both start the same way: find the project folder
(`CLAUDE_PROJECT_DIR`, else `cwd` from the hook input), and **exit 0 at once if
`.claude/sdlc.json` is missing or cannot be read.**

**`spec_gate.py`** — PreToolUse, matcher `Edit|Write|MultiEdit|NotebookEdit`

Rule 1 — the code gate:
- Ignore files outside the project folder.
- If the file is inside one of `code_paths` and no `specs/**/plan.md` has status
  `Approved` or `Built` → block (exit 2) with a clear message:
  `Blocked by sdlc: no open plan. Code in src/ needs a plan.md with Status Approved or Built (plans found: 001-login=Tested). Run /sdlc:new-spec or /sdlc:plan.`
- Otherwise allow.

Rule 2 — plan status moves in order, and only a human approves:
- Applies to any `plan.md` under `specs/`.
- Work out the status **before** (on disk now; "none" if the file is new) and **after**
  (for `Write`, from the new content; for `Edit`/`MultiEdit`, apply the replacements to
  the current text in memory and read the result).
- Allowed for Claude:

  | Before | After |
  |---|---|
  | none (new file) | Draft |
  | any | same as before (status unchanged) |
  | Approved | Built |
  | Built | Tested |

- Anything else is blocked. Examples: Draft → Approved, Draft → Built, new file that says
  Built, Tested → Built, a status line removed. Message for → Approved:
  `Blocked by sdlc: only a human can approve a plan. Ask the user to change the Status line to Approved.`
  Other messages name the allowed next step.
- An approved plan's other text may still be edited (the playbook says to update the plan
  when the build changes). The status line is what the gate trusts.

Rule 3 — the settings file:
- If `.claude/sdlc.json` already exists, block any Claude edit to it:
  `Blocked by sdlc: only a human edits .claude/sdlc.json.` (Setup creates it once.)

**`session_status.py`** — SessionStart
- Prints a short note (at most about 15 lines, far under the 10,000-character hook limit)
  that Claude sees at the start. Written as plain facts, not commands:
  "This project uses the sdlc workflow (intent → spec → plan → build → test → log).
  Code in src/, tests/ needs a plan a human approved. Library code is checked against
  current docs, not memory. Open plan: 003-search (Built). Last progress 'Next': ….
  Full rules: the sdlc:workflow skill. Overview: /sdlc:status."
- Also runs on resume.
- Nothing is printed in projects without `.claude/sdlc.json`.

**Known limit (written in the README):** hooks watch Claude's file tools, not shell
commands. Claude could still write a file with a shell command. The `workflow` skill tells
it not to.

### 5.8 Testing and proof

- **Unit tests (pytest)** for every rule of both scripts, run as real subprocesses with fake
  hook input, like the old `tests/test_hooks.py`:
  - no `.claude/sdlc.json` → always allow, prints nothing;
  - broken JSON config → allow;
  - file in `code_paths` + no plan / Draft / Tested → block; Approved / Built → allow;
  - grouped specs (`specs/<part>/NNN/plan.md`) are found;
  - files outside `code_paths` and outside the project → allow;
  - status moves: every row of the Rule 2 table allowed; Draft → Approved, Draft → Built,
    new file with Built/Approved, Tested → Built, status line removed → blocked; for Write,
    Edit and MultiEdit;
  - loose status spellings (`Status: approved`, `**Status**: Built`) are read correctly;
  - an Approved plan's body stays editable when the status line is unchanged;
  - editing an existing `.claude/sdlc.json` → block; creating it → allow;
  - session note lists the open plan and the last "Next" lines.
- **Structure check:** `claude plugin validate .` passes.
- **End-to-end check by hand:** install from a local path into a fresh sample project; run
  setup, new-spec, plan; see the gate block and then allow; run log-progress and status.
  Then install from GitHub the same way a stranger would.
- A GitHub Actions workflow runs pytest and `claude plugin validate` on every push
  (builder may drop the validate step if the CLI is not easy to install in CI).

### 5.9 Releases and updates

- `version` lives only in `plugin.json` (semantic versions: 0.1.0, 0.2.0, …). Users only
  get changes when it goes up, so every release bumps it and adds a CHANGELOG line.
- README tells users how to update (`/plugin marketplace update neemydev`) and how to turn
  on auto-update.

### 5.10 README (for strangers)

Plain language, short. What it is (with a picture of the steps), install (two commands),
quick start (setup → new-spec → plan → log-progress), what the hooks do and how to turn
the workflow off (delete `.claude/sdlc.json`), the known limit, credit and link to the
Anthropic course, and a clear line: "Not an official Anthropic product."

## 6. Decided by the owner

- Build a **plugin** (approach A), public on the personal GitHub account.
- Version 1 = playbook stages 1–4 + progress log.
- Generic for anyone, not tied to LiveKit; learning-only parts left out.
- Names are final: repo `ai-native-sdlc`, marketplace `neemydev`, plugin `sdlc`.

## 7. Calls made by Claude (owner can change)

- Opt-in file `.claude/sdlc.json` with `code_paths`, suggested by setup.
- Project-wide gate in v1 (no per-part matching).
- Rule 2 (only a human approves) is a real hook, not only a rule in text. Status moves one
  step at a time; Claude cannot jump Draft → Built. (Found by the design review.)
- Claude cannot edit `.claude/sdlc.json` once it exists.
- Three rule layers: general rules in the plugin, a session note, project facts in
  `.claude/rules/sdlc.md`. CLAUDE.md is never touched.
- "Current docs, not memory" is a general rule for every project.
- A SessionStart note so new sessions know where work stands.
- A `/sdlc:status` command.
- `.env` blocker, Windows, shell-command watching: out of v1.
- Python 3 standard library for hooks; MIT licence.

## 8. Left to the builder

- Exact wording of skills, templates and block messages (plain and short).
- How setup guesses `code_paths` from the files it finds.
- Internal structure of the Python scripts and tests.
- The exact `hooks.json` command form (must work when the plugin folder path has spaces).
