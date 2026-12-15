---
name: setup
description: Turn on the sdlc workflow (intent → spec → plan → build → test → progress log) in this project. Creates .claude/sdlc.json, .claude/rules/sdlc.md, specs/README.md and progress/log.md.
disable-model-invocation: true
---

# Set up the sdlc workflow

Explain each step in one short line as you go. Ask one question at a time.

## 1. Already set up?

If `.claude/sdlc.json` exists, the workflow is already on.
Show its contents and the contents of `.claude/rules/sdlc.md`.
You can't edit `.claude/sdlc.json` (the plan gate blocks it), so tell the user
exactly what to change by hand if they want different code folders. Then stop.

## 2. Which folders hold code?

Look at the top-level folders and files (package files, lock files, source folders).
If `specs/requirements/` has a document (made with `/sdlc:discover`), read its
"Tools and services" and "Build order": they say which folders the project will have.
Suggest the folders that hold code and tests, for example `src/` and `tests/`.
In an empty folder with no requirements document, suggest `src/` and `tests/`, and say
they can be changed later by hand in `.claude/sdlc.json`.
Don't suggest `specs/`, `progress/`, `docs/` or `.claude/` (they are never guarded).
Ask the user to confirm or change the list.

## 3. Test command and docs

Ask, one at a time, suggesting an answer from what you found:
1. "What command runs all the tests?" (look at package files, Makefile, CI files)
2. "Which docs should I use for this project?" Look in `.mcp.json` for docs servers,
   in `.claude/skills/` for skills, and in package files for the main libraries.
   Suggest a short list: a docs server or skill if there is one, else official doc sites.

## 4. Create the files

Create only files that don't exist yet. Never overwrite. CLAUDE.md is not touched.

| File | From |
|---|---|
| `.claude/rules/sdlc.md` | `${CLAUDE_PLUGIN_ROOT}/templates/project-rules.md`, filled in with the answers |
| `specs/README.md` | `${CLAUDE_PLUGIN_ROOT}/templates/specs-README.md` |
| `progress/log.md` | `${CLAUDE_PLUGIN_ROOT}/templates/progress-log.md`, with a first entry: today's date, "Set up the sdlc workflow", Next: "Start the first feature with /sdlc:new-spec" (or "Build step 1 with /sdlc:new-spec step 1" when `specs/requirements/` has a document) |
| `.claude/sdlc.json` | write last: `{"version": 1, "code_paths": [<confirmed folders>]}` |

Read each template with the Read tool, then write the new file.
Write `code_paths` without `./`, for example `["src", "tests"]`.

## 5. Finish

Show the list of files you created. Tell the user:
- The workflow is on. Code in the chosen folders now needs a plan they approved.
- `.env` files (secret keys) are now off-limits to Claude; `.env.example` is still fine.
  To turn only that guard off, they add `"protect_env": false` to `.claude/sdlc.json` by hand.
- To change the folders later, they edit `.claude/sdlc.json` by hand.
- To turn it off, they delete `.claude/sdlc.json`.
- Suggest they commit these files, and give a ready-to-copy message:
  `Turn on the sdlc workflow`.
- Next step: `/sdlc:new-spec <short idea>`. If `specs/requirements/` has a document, the next step is
  `/sdlc:new-spec step 1` instead.
