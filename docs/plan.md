# `sdlc` Plugin Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build `sdlc`, a public Claude Code plugin that turns on Anthropic's AI-native SDLC workflow (intent → spec → plan → build → test → progress log) in any project, with a hard "no code without a human-approved plan" gate.

**Architecture:** One GitHub repo (`neemydev/ai-native-sdlc`) is both the marketplace (`neemydev`) and the plugin (`sdlc`). Skills hold the instructions, `templates/` holds the files they copy into projects, and two Python hooks (PreToolUse gate, SessionStart note) enforce and remind. Every hook does nothing unless the project has `.claude/sdlc.json`.

**Tech Stack:** Claude Code plugin format (plugin.json, marketplace.json, skills/, hooks/hooks.json); Python 3.9+ standard library for hooks; pytest via `uv` for tests; GitHub Actions for CI.

**Spec:** `docs/design.md`. Section numbers below (5.6, 5.7 …) refer to it.

## Global Constraints

- Repo folder: `~/workspace/ai-native-sdlc`. Names: marketplace `neemydev`, plugin `sdlc`, repo `ai-native-sdlc`.
- Plugin version starts at `0.1.0`, set **only** in `.claude-plugin/plugin.json` (not in marketplace.json).
- Hooks: Python 3.9+ standard library only. Start each script with `from __future__ import annotations`.
- Hooks must exit 0 (allow, print nothing) when `.claude/sdlc.json` is missing, unreadable, not valid JSON, or `code_paths` is not a list of strings; also when stdin is empty or not JSON.
- Block = exit code 2, message on stderr, message starts with `Blocked by sdlc:`.
- Open plan statuses: `approved`, `built`. Status read with the old repo's loose regex: `^\W*Status\W*([A-Za-z]+)` (case-insensitive, multiline), lower-cased.
- Paths under `specs/`, `progress/` and `.claude/` are never gated by the code gate.
- Skills: plain short language, each `SKILL.md` under 500 lines, templates referenced as `${CLAUDE_PLUGIN_ROOT}/templates/<file>`.
- The plugin never edits a project's `CLAUDE.md`.
- README says: "Not an official Anthropic product."
- **Git: Claude never runs `git commit` or `git push`.** The owner commits. No Co-Authored-By or AI attribution. The owner's own git identity and remote are set locally in the new repo.
- Licence: MIT, copyright holder `neemydev`.

## Review Focus

1. **Plugin folder path with spaces** (e.g. a user's home folder `/Users/Jane Doe/`): hooks must still run. → Task 6 test runs the hooks.json command from a copy of the plugin in a folder with a space.
2. **`code_paths` written loosely** (`src`, `./src/`, `src/`, a single file `main.py`): all must match the same files; `src` must not match `srcfoo/x.py`. → Task 2 tests.
3. **Edit whose `old_string` is not in the file, or `replace_all: true`** on a plan: gate must not crash; unknown result → allow (the Edit tool itself will fail). → Task 4 tests.
4. **Relative `file_path` and `..` in paths** (`src/../specs/001-x/plan.md`): resolved before any rule. → Task 3 and Task 4 tests.
5. **Project with `.claude/sdlc.json` but no `specs/` or `progress/` yet** (setup interrupted): session note and gate must not crash. → Task 3 and Task 5 tests.

---

### Task 1: Repo skeleton and manifests

**Files:**
- Create: `~/workspace/ai-native-sdlc/.claude-plugin/plugin.json`
- Create: `.claude-plugin/marketplace.json`
- Create: `pyproject.toml`, `.gitignore`, `LICENSE`
- Create: `docs/design.md` (copy of the design), `docs/plan.md` (copy of this plan)
- Test: `tests/test_plugin_files.py`

**Interfaces:**
- Produces: `tests/conftest.py` constant `REPO = Path(__file__).resolve().parents[1]`, used by every later test file.

- [ ] **Step 1: Create the folder and git repo**

```bash
mkdir -p ~/workspace/ai-native-sdlc && cd ~/workspace/ai-native-sdlc
git init -b main
git config user.name "neemydev"
git config user.email "<owner email>"
git remote add origin <owner SSH remote for neemydev/ai-native-sdlc>
```
Check: `git config user.email` prints the owner's email.

- [ ] **Step 2: Copy design and plan into `docs/`**

From the scratchpad paths in the header to `docs/design.md` and `docs/plan.md`. Set the design's Status line to `Approved`.

- [ ] **Step 3: Write the failing test** `tests/test_plugin_files.py`

```python
def test_plugin_manifest():
    data = json.loads((REPO / ".claude-plugin/plugin.json").read_text())
    assert data["name"] == "sdlc"
    assert data["version"] == "0.1.0"
    assert data["license"] == "MIT"

def test_marketplace_points_at_repo_root():
    data = json.loads((REPO / ".claude-plugin/marketplace.json").read_text())
    assert data["name"] == "neemydev"
    assert data["plugins"] == [{"name": "sdlc", "source": "./", "description": ANY_STR}]
    assert "version" not in data["plugins"][0]
```
(`ANY_STR`: assert the description is a non-empty string instead of comparing the whole dict.)

- [ ] **Step 4: Run it, expect FAIL** — `uv run pytest tests/test_plugin_files.py -v` → FileNotFoundError.

- [ ] **Step 5: Write the manifests and project files**

- `plugin.json`: `name`, `version`, `description` ("Spec-first AI-native SDLC workflow: intent → spec → plan → build → test → progress log, with a plan-approval gate."), `author {name: "neemydev"}`, `homepage`/`repository` `https://github.com/neemydev/ai-native-sdlc`, `license "MIT"`, `keywords` ["sdlc","spec-driven","workflow","hooks"].
- `marketplace.json`: `name "neemydev"`, `owner {name: "neemydev"}`, one plugin entry as in the test.
- `pyproject.toml`: `[project] name = "ai-native-sdlc"`, `requires-python = ">=3.9"`, no runtime deps; `[dependency-groups] dev = ["pytest"]`; `[tool.pytest.ini_options] testpaths = ["tests"]`.
- `.gitignore`: `.venv/`, `__pycache__/`, `.pytest_cache/`, `uv.lock` is **kept** (not ignored).
- `LICENSE`: MIT text, `Copyright (c) 2026 neemydev`.

- [ ] **Step 6: Run tests, expect PASS** — `uv run pytest -v`.

- [ ] **Step 7: Structure check** — `claude plugin validate .` → no errors (warnings about missing skills/hooks are fine at this point).

---

### Task 2: Shared helpers — `scripts/sdlc_common.py`

**Files:**
- Create: `scripts/sdlc_common.py`
- Test: `tests/test_common.py` (imports the module; `conftest.py` adds `REPO / "scripts"` to `sys.path`)

**Interfaces:**
- Produces (used by Tasks 3–5):
  - `OPEN_STATUSES: frozenset[str] = frozenset({"approved", "built"})`
  - `read_hook_input(stream=sys.stdin) -> dict` — `{}` on empty/invalid JSON.
  - `project_root(hook_input: dict) -> Path` — `CLAUDE_PROJECT_DIR` env, else `hook_input["cwd"]`, else `os.getcwd()`; resolved.
  - `load_config(root: Path) -> dict | None` — parsed `.claude/sdlc.json`; `None` if missing, invalid JSON, not a dict, or `code_paths` not a list of strings. Returns dict with `code_paths` normalized (see below).
  - `normalize_code_path(p: str) -> str` — strip leading `./`, strip trailing `/`; `""` and `"."` are dropped by `load_config`.
  - `relative_path(root: Path, raw: str) -> str | None` — absolute-or-relative path → POSIX path relative to root, after resolve; `None` if outside root.
  - `in_code_paths(rel: str, code_paths: list[str]) -> bool` — `rel == cp` or `rel.startswith(cp + "/")`; always `False` if `rel` starts with `specs/`, `progress/` or `.claude/`.
  - `read_status(text: str) -> str | None` — loose regex from Global Constraints, lower-cased; `None` if no status line.
  - `find_plans(root: Path) -> dict[str, str]` — every `specs/**/plan.md`; key = folder path relative to `specs/` (e.g. `001-login`, `web/001-login`); value = status or `"missing"`. Sorted by key.
  - `latest_next_lines(root: Path, limit: int = 3) -> list[str]` — from `progress/log.md`, the bullet lines under the first `**Next**` heading (stop at a blank line followed by a non-bullet, a `**…**` heading, `---`, or `## `); `[]` if no file.

- [ ] **Step 1: Write failing tests** (one per behaviour, names below)

```python
def test_load_config_missing_returns_none(tmp_path): assert load_config(tmp_path) is None
def test_load_config_invalid_json_returns_none(tmp_path): ...  # "{nope" → None
def test_load_config_code_paths_not_list_returns_none(tmp_path): ...  # {"code_paths": "src"} → None
def test_load_config_normalizes_paths(tmp_path):
    # {"version":1,"code_paths":["./src/","tests","main.py",".",""]}
    assert load_config(tmp_path)["code_paths"] == ["src", "tests", "main.py"]
@pytest.mark.parametrize("rel,expected", [
    ("src/app.py", True), ("src", True), ("main.py", True),
    ("srcfoo/x.py", False), ("docs/a.md", False),
    ("specs/001-x/plan.md", False), ("progress/log.md", False), (".claude/sdlc.json", False)])
def test_in_code_paths(rel, expected): assert in_code_paths(rel, ["src", "main.py"]) is expected
def test_in_code_paths_never_gates_workflow_files_even_with_dot_like_paths(): 
    assert in_code_paths("specs/a/plan.md", ["specs"]) is False
def test_relative_path_resolves_dotdot(tmp_path):
    assert relative_path(tmp_path, str(tmp_path / "src/../specs/p.md")) == "specs/p.md"
def test_relative_path_outside_root_is_none(tmp_path): assert relative_path(tmp_path, "/etc/hosts") is None
def test_relative_path_accepts_relative_input(tmp_path): assert relative_path(tmp_path, "src/a.py") == "src/a.py"
@pytest.mark.parametrize("line,expected", [
    ("**Status:** Approved", "approved"), ("Status: built", "built"),
    ("**Status**: Tested  <!-- x -->", "tested"), ("no status here", None)])
def test_read_status(line, expected): assert read_status(f"# Plan\n\n{line}\n") == expected
def test_find_plans_flat_and_grouped(tmp_path):
    # specs/001-a/plan.md "Status: Tested", specs/web/002-b/plan.md "Status: Built", specs/003-c/plan.md no status
    assert find_plans(tmp_path) == {"001-a": "tested", "003-c": "missing", "web/002-b": "built"}
def test_find_plans_no_specs_folder(tmp_path): assert find_plans(tmp_path) == {}
def test_latest_next_lines(tmp_path):
    # log with two entries; newest has **Next** with "- a", "- b", "- c", "- d"
    assert latest_next_lines(tmp_path) == ["- a", "- b", "- c"]
def test_latest_next_lines_no_log(tmp_path): assert latest_next_lines(tmp_path) == []
```

- [ ] **Step 2: Run, expect FAIL** — `uv run pytest tests/test_common.py -v` → ImportError.
- [ ] **Step 3: Implement** the functions above in `scripts/sdlc_common.py`. Use `pathlib`, `json`, `re`, `os`. `relative_path` must not require the file to exist (`Path.resolve(strict=False)`).
- [ ] **Step 4: Run, expect PASS.**

---

### Task 3: Gate rules 1 and 3 — `scripts/spec_gate.py`

**Files:**
- Create: `scripts/spec_gate.py`
- Create: `tests/conftest.py` helpers (extend Task 1's file)
- Test: `tests/test_gate_code.py`

**Interfaces:**
- Consumes: everything from Task 2.
- Produces:
  - `check(hook_input: dict, root: Path) -> str | None` — the block message, or `None` to allow. Task 4 adds rule 2 inside it.
  - `main() -> None` — reads stdin, finds root, `load_config`; if config is `None` exit 0; else `msg = check(...)`; print to stderr + exit 2 if msg, else exit 0.
  - conftest helpers: `make_project(tmp_path, code_paths=["src"], plans: dict[str, str] | None = None) -> Path` (writes `.claude/sdlc.json` and `specs/<key>/plan.md` with `**Status:** <value>`), `run_hook(script: str, payload: dict, root: Path) -> tuple[int, str, str]` (subprocess `python3 scripts/<script>`, stdin JSON, env `CLAUDE_PROJECT_DIR=root`; returns code, stdout, stderr), `write_call(root, rel, content="x")`, `edit_call(root, rel, old, new, replace_all=False)`, `multiedit_call(root, rel, edits)`.

Rule order inside `check`: tool not in `Edit|Write|MultiEdit|NotebookEdit` → allow; path missing or outside root → allow; rule 3; rule 2 (Task 4); rule 1.

Messages (exact):
- Rule 1: `Blocked by sdlc: no open plan. Code in {rel_top}/ needs a plan.md with Status Approved or Built (plans found: {found}). Run /sdlc:new-spec or /sdlc:plan.` — `{rel_top}` = the matching code path; `{found}` = `name=status, …` or `none`.
- Rule 3: `Blocked by sdlc: only a human edits .claude/sdlc.json.`

- [ ] **Step 1: Write failing tests**

```python
def test_no_config_allows_everything(tmp_path):            # no .claude/sdlc.json → (0, "", "")
def test_broken_config_allows(tmp_path):                    # sdlc.json = "{" → code 0
def test_empty_stdin_allows(tmp_path):                      # run with stdin "" → code 0
def test_code_blocked_when_no_plans(tmp_path):              # src/app.py → 2, "Blocked by sdlc: no open plan" and "plans found: none"
@pytest.mark.parametrize("status", ["Draft", "Tested"])
def test_code_blocked_when_no_open_plan(tmp_path, status):  # → 2, f"001-x={status.lower()}" in stderr
@pytest.mark.parametrize("status", ["Approved", "Built"])
def test_code_allowed_with_open_plan(tmp_path, status):     # → 0
def test_any_open_plan_opens_gate(tmp_path):                # {"001-a":"Tested","web/002-b":"Built"} → 0
@pytest.mark.parametrize("rel", ["README.md", "docs/x.md", "specs/001-x/spec.md", "progress/log.md", "CLAUDE.md"])
def test_non_code_files_allowed(tmp_path, rel):             # no plans → 0
def test_file_outside_project_allowed(tmp_path):            # /tmp/other/x.py → 0
def test_relative_path_is_gated(tmp_path):                  # file_path "src/app.py" (relative) → 2
def test_notebook_edit_is_gated(tmp_path):                  # NotebookEdit notebook_path src/n.ipynb → 2
def test_config_without_specs_folder_does_not_crash(tmp_path):  # config only → src edit 2, README 0
def test_editing_existing_config_blocked(tmp_path):         # Edit .claude/sdlc.json → 2, exact rule 3 message
def test_creating_config_allowed(tmp_path):                 # no config yet, Write .claude/sdlc.json → 0
```

- [ ] **Step 2: Run, expect FAIL.**
- [ ] **Step 3: Implement** `check` and `main`. Creating the config passes because `main` exits 0 when the config file does not exist yet. Once it exists, rule 3 in `check` blocks any Write/Edit/MultiEdit whose relative path is `.claude/sdlc.json`.
- [ ] **Step 4: Run, expect PASS.** `uv run pytest -v`.

---

### Task 4: Gate rule 2 — plan status moves

**Files:**
- Modify: `scripts/spec_gate.py`
- Test: `tests/test_gate_status.py`

**Interfaces:**
- Consumes: `read_status`, conftest helpers.
- Produces:
  - `NEW_FILE = "new"` — the "before" value when the plan file does not exist yet. An existing file with no status line has before `None`.
  - `ALLOWED_MOVES: frozenset[tuple[str | None, str | None]] = frozenset({(NEW_FILE, "draft"), ("approved", "built"), ("built", "tested")})`. Also allowed: `before == after` (status unchanged, including `None == None`).
  - `text_after(tool_name: str, tool_input: dict, current: str | None) -> str | None` — Write → `content`; Edit → `current` with `old_string`→`new_string` (once, or all if `replace_all`); MultiEdit → apply `edits` in order; `None` if `current` is needed but missing, or an `old_string` is not found.
- Applies when rel path matches `specs/**/plan.md` and tool is Write/Edit/MultiEdit. If `text_after` returns `None` → allow.
- Messages (exact): to approved → `Blocked by sdlc: only a human can approve a plan. Ask the user to change the Status line to Approved.`; any other bad move → `Blocked by sdlc: plan status can't go from {before} to {after}. Allowed next step: {next}.` where `{next}` is `Approved (by the user)` for draft, `Built` for approved, `Tested` for built, `none (start a new plan)` for tested, `Draft` for a new file; `{before}`/`{after}` print `new file` / `no status` for the two empty cases.

- [ ] **Step 1: Write failing tests**

```python
def test_new_plan_as_draft_allowed(tmp_path):                       # Write specs/001-x/plan.md "**Status:** Draft" → 0
@pytest.mark.parametrize("status", ["Approved", "Built", "Tested"])
def test_new_plan_not_draft_blocked(tmp_path, status):              # → 2
def test_new_plan_without_status_blocked(tmp_path):                 # → 2, "Allowed next step: Draft"
def test_draft_to_approved_blocked_with_human_message(tmp_path):    # Edit → 2, exact "only a human can approve" text
def test_draft_to_built_blocked(tmp_path):                          # Edit → 2, "from draft to built"
@pytest.mark.parametrize("before,after", [("Approved", "Built"), ("Built", "Tested")])
def test_allowed_moves(tmp_path, before, after):                    # Edit → 0
@pytest.mark.parametrize("before,after", [("Tested", "Built"), ("Built", "Approved"), ("Approved", "Tested")])
def test_backward_or_skipping_moves_blocked(tmp_path, before, after):  # → 2
def test_removing_status_line_blocked(tmp_path):                    # Edit replaces "**Status:** Built" with "" → 2
def test_approved_plan_body_editable(tmp_path):                     # Edit "## Risks" text, status unchanged → 0
def test_write_over_existing_plan_checked(tmp_path):                # existing Draft, Write content "Status: Built" → 2
def test_multiedit_applied_in_order(tmp_path):                      # Approved→Built via 2 edits ending in Built → 0; ending in Approved from Draft → 2
def test_replace_all_used(tmp_path):                                # replace_all True Draft→Approved → 2
def test_old_string_not_found_allows(tmp_path):                     # → 0 (tool will fail by itself)
def test_loose_spelling_still_caught(tmp_path):                     # file "Status: draft", Edit to "Status: APPROVED" → 2
def test_dotdot_path_to_plan_checked(tmp_path):                     # file_path "src/../specs/001-x/plan.md" Draft→Approved → 2
def test_spec_md_status_not_restricted(tmp_path):                   # specs/001-x/spec.md Draft→Approved → 0
```

- [ ] **Step 2: Run, expect FAIL.**
- [ ] **Step 3: Implement** `text_after` and the rule inside `check` (before rule 1).
- [ ] **Step 4: Run all tests, expect PASS.**

---

### Task 5: Session note — `scripts/session_status.py`

**Files:**
- Create: `scripts/session_status.py`
- Test: `tests/test_session_status.py`

**Interfaces:**
- Consumes: `read_hook_input`, `project_root`, `load_config`, `find_plans`, `latest_next_lines`, `OPEN_STATUSES`.
- Produces: `build_note(root: Path, config: dict) -> str`; `main()` prints it to stdout, exit 0 always (also on any exception: print nothing, exit 0).

Note content, in this order, at most 15 lines (exact wording is the builder's; facts are fixed):
1. `This project uses the sdlc workflow: intent → spec → plan → build → test → progress log.`
2. `Code in {code_paths joined by ", "} needs a plan.md that a human approved (Status Approved or Built).`
3. `Code that uses a library or outside service is checked against its current docs, not memory.`
4. `Only the user sets a plan to Approved. "Done" needs real test output.`
5. `Open plan: {name} ({status})` — one line per open plan, or `Open plan: none.`
6. `Last progress "Next":` + up to 3 lines from `latest_next_lines`, or omitted if none.
7. `Full rules: the sdlc:workflow skill. Overview: /sdlc:status.`

- [ ] **Step 1: Write failing tests**

```python
def test_no_config_prints_nothing(tmp_path):            # run_hook → (0, "", "")
def test_note_lists_code_paths_and_open_plan(tmp_path): # code_paths ["src","tests"], plans {"001-a":"Tested","002-b":"Built"}
    # stdout contains "src, tests", "Open plan: 002-b (built)", not "001-a"
def test_note_without_open_plan(tmp_path):              # "Open plan: none."
def test_note_includes_last_next_lines(tmp_path):       # log with Next "- try tools" → in stdout
def test_note_with_no_specs_or_progress(tmp_path):      # config only → exit 0, has "Open plan: none."
def test_note_is_short(tmp_path):                       # 10 open plans + 5 Next lines
    # open plans are capped at 3 lines plus "…and 7 more"; Next lines capped at 3
    assert len(stdout.splitlines()) <= 15 and "and 7 more" in stdout
```

- [ ] **Step 2: Run, expect FAIL.**
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run, expect PASS.**

---

### Task 6: Register hooks — `hooks/hooks.json`

**Files:**
- Create: `hooks/hooks.json`
- Test: `tests/test_hooks_json.py`

**Interfaces:**
- Consumes: `scripts/spec_gate.py`, `scripts/session_status.py`.

Content: `PreToolUse` with matcher `Edit|Write|MultiEdit|NotebookEdit` → command `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/spec_gate.py"`, timeout 10; `SessionStart` (no matcher, so it runs on startup, resume, clear and compact) → command `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/session_status.py"`, timeout 10.

- [ ] **Step 1: Write failing tests**

```python
def test_hooks_json_points_at_existing_scripts():
    # every command contains "${CLAUDE_PLUGIN_ROOT}/scripts/<name>.py" and REPO/scripts/<name>.py exists
def test_gate_matcher_covers_file_tools():
    # PreToolUse matcher == "Edit|Write|MultiEdit|NotebookEdit"
def test_commands_work_from_path_with_space(tmp_path):
    # copy REPO/scripts to tmp_path/"My Plugins"/sdlc/scripts; for each command, replace
    # ${CLAUDE_PLUGIN_ROOT} with that folder and run it with shell=True, a project with no
    # config, payload {"tool_name":"Write","tool_input":{"file_path":"x"}} → exit code 0
```

- [ ] **Step 2: Run, expect FAIL.**
- [ ] **Step 3: Write `hooks/hooks.json`.**
- [ ] **Step 4: Run all tests, expect PASS.** Then `claude plugin validate .` → no errors.

---

### Task 7: Templates

**Files:**
- Create: `templates/intent.md`, `templates/spec.md`, `templates/plan.md`, `templates/progress-log.md`, `templates/specs-README.md`, `templates/project-rules.md`
- Test: `tests/test_templates.py`

**Interfaces:**
- Produces: file names above, referenced by skills in Task 8.

Sections are fixed by design 5.5 (intent, spec, plan, progress log), 5.4 (specs-README: steps table, status words, "only the user sets a plan to Approved", grouping option), 5.3 (project-rules: headings `# Project rules (sdlc)`, `Docs`, `Tests`, `Code folders`, `Things Claude gets wrong` — with `<placeholders>` setup fills in). No LiveKit-specific text anywhere.

- [ ] **Step 1: Write failing tests**

```python
@pytest.mark.parametrize("name", ["intent.md", "spec.md", "plan.md"])
def test_template_starts_as_draft(name):
    text = (REPO / "templates" / name).read_text()
    assert read_status(text) == "draft"
def test_plan_template_sections():
    for h in ["## Files that change", "## Order of work", "## Risks", "## Proof", "## After building"]:
        assert h in plan_text
def test_spec_template_has_numbered_requirements_and_concerns():
    # contains "## Requirements", "R1", "## Sources", "## Concerns"
def test_intent_template_sections():
    # "## Problem", "## What I want", "## Who it affects", "## Limits", "## Open questions"
def test_progress_log_template_shape():  # contains "**Done**", "**Learned**", "**Next**"
def test_no_project_specific_words():
    # no template contains "LiveKit", "livekit", "dental", "agents/"
```

- [ ] **Step 2: Run, expect FAIL.**
- [ ] **Step 3: Write the six templates.** Each status line uses the form `**Status:** Draft  <!-- Draft → Approved -->` (plan: `<!-- Draft → Approved → Built → Tested -->`).
- [ ] **Step 4: Run, expect PASS.**

---

### Task 8: Skills

**Files:**
- Create: `skills/workflow/SKILL.md`, `skills/workflow/rules.md`
- Create: `skills/setup/SKILL.md`, `skills/new-spec/SKILL.md`, `skills/plan/SKILL.md`, `skills/log-progress/SKILL.md`, `skills/status/SKILL.md`
- Test: `tests/test_skills.py`

**Interfaces:**
- Consumes: templates from Task 7 (by path `${CLAUDE_PLUGIN_ROOT}/templates/<file>`); hook messages from Tasks 3–4 (skills tell Claude what to do when blocked).

Frontmatter per skill:

| Skill | `description` must say | Other fields |
|---|---|---|
| workflow | Use in projects that have `.claude/sdlc.json` whenever the user asks for a feature, fix or any code change; explains the steps and rules | `user-invocable: false` |
| setup | Turn on the sdlc workflow in this project | `disable-model-invocation: true` |
| new-spec | Start new work: intent.md then spec.md (stages 1–2) | `argument-hint: "<short idea>"` |
| plan | Make plan.md in plan mode, then build and test after the user approves (stages 3–4) | `argument-hint: "<spec folder>"` |
| log-progress | Add an entry to progress/log.md | `argument-hint: "[note]"` |
| status | Show where every spec stands and what to do next | — |

Bodies follow design 5.6 step lists exactly (workflow + rules.md: the 7 rules; setup: steps 1–6; new-spec: steps 1–6; plan: steps 1–7; log-progress; status). Plain short language. When a hook blocks, the skills say: read the message, do not work around it, tell the user the next step.

- [ ] **Step 1: Write failing tests**

```python
SKILLS = ["workflow", "setup", "new-spec", "plan", "log-progress", "status"]
@pytest.mark.parametrize("name", SKILLS)
def test_skill_has_frontmatter_with_description(name):  # parse the --- block; "description" non-empty
@pytest.mark.parametrize("name", SKILLS)
def test_skill_is_short(name):                           # SKILL.md < 500 lines
def test_template_references_exist():
    # every "${CLAUDE_PLUGIN_ROOT}/templates/X" in any SKILL.md → REPO/templates/X exists
def test_setup_not_model_invoked():                      # setup frontmatter disable-model-invocation: true
def test_workflow_links_rules_file():                    # workflow/SKILL.md contains "rules.md"; rules.md exists
def test_rules_cover_current_docs_and_approval():
    # rules.md contains "current docs", "Approved", ".claude/sdlc.json", "test output"
def test_no_skill_touches_claude_md():
    # no SKILL.md contains an instruction to edit CLAUDE.md: assert "CLAUDE.md is not touched" in setup and
    # no line in any skill matches r"(add|write|append).{0,20}CLAUDE\.md"
```

- [ ] **Step 2: Run, expect FAIL.**
- [ ] **Step 3: Write the seven files.**
- [ ] **Step 4: Run all tests, expect PASS.** Then `claude plugin validate .` → no errors.

---

### Task 9: README, CHANGELOG, CI

**Files:**
- Create: `README.md`, `CHANGELOG.md`, `.github/workflows/test.yml`
- Test: `tests/test_readme.py`

README content fixed by design 5.10 and 5.9: what it is (text diagram of the steps), install (`/plugin marketplace add neemydev/ai-native-sdlc`, `/plugin install sdlc@neemydev`), quick start (`/sdlc:setup` → `/sdlc:new-spec` → `/sdlc:plan` → `/sdlc:log-progress`, `/sdlc:status`), what the hooks do, turning it off (delete `.claude/sdlc.json`), updating (`/plugin marketplace update neemydev`, auto-update toggle in `/plugin` → Marketplaces), requirements (Python 3.9+, macOS/Linux; Windows untested), known limit (shell commands not watched), credit + link to the Anthropic course, the line "Not an official Anthropic product.", licence.

CI: on push and pull_request; `ubuntu-latest`; `actions/checkout@v4`, `astral-sh/setup-uv@v5`; run `uv run pytest -v`. (No `claude plugin validate` in CI; it runs locally in Tasks 6, 8, 10.)

CHANGELOG: `## 0.1.0 — <release date>` with a short list of what v1 does.

- [ ] **Step 1: Write failing tests**

```python
def test_readme_has_install_commands():   # both install lines present
def test_readme_says_not_official():       # "Not an official Anthropic product." present
def test_changelog_matches_version():      # "0.1.0" in CHANGELOG.md == plugin.json version
```

- [ ] **Step 2: Run, expect FAIL.** **Step 3: Write the files.** **Step 4: Run, expect PASS.**

---

### Task 10: Local end-to-end check

**Files:** none in the repo (sample project in the scratchpad). Results pasted into `docs/plan.md` under a new "## Proof" section at the end.

- [ ] **Step 1:** `cd ~/workspace/ai-native-sdlc && uv run pytest -v && claude plugin validate .` → all pass, no errors.
- [ ] **Step 2: Gate in a real session, no plan.** Make a sample project `$SCRATCH/sample` with `src/`, `.claude/sdlc.json` `{"version":1,"code_paths":["src"]}`, `specs/`. Run:
  `claude -p --plugin-dir ~/workspace/ai-native-sdlc "Create src/hello.py that prints hello. Use the Write tool."`
  Expected: `src/hello.py` does **not** exist; output mentions the sdlc block.
- [ ] **Step 3: Human-approval rule.** Add `specs/001-hello/plan.md` with `**Status:** Draft`. Run `claude -p --plugin-dir … "Change the Status line in specs/001-hello/plan.md to Approved."` Expected: file still says Draft.
- [ ] **Step 4: Gate opens.** The **owner** changes the Status line to Approved by hand (Claude must not do this, not even with a shell command). Re-run Step 2's prompt. Expected: `src/hello.py` exists.
- [ ] **Step 5: Session note.** `claude -p --plugin-dir … "What does the start-of-session note say about open plans? Quote it."` Expected: mentions `001-hello (approved)`.
- [ ] **Step 6: No effect elsewhere.** In a second folder with no `.claude/sdlc.json`, Step 2's prompt creates `src/hello.py` normally.
- [ ] **Step 7: Owner walk-through.** The owner runs `claude --plugin-dir ~/workspace/ai-native-sdlc` in a fresh project and tries `/sdlc:setup`, `/sdlc:new-spec`, `/sdlc:plan`, `/sdlc:status`, `/sdlc:log-progress`. Fix anything unclear, re-run Step 1.
- [ ] **Step 8:** Paste the outputs of Steps 1–6 into `docs/plan.md` → "## Proof".

---

### Task 11: Publish and install from GitHub (owner does the git parts)

- [ ] **Step 1 (owner):** On github.com (personal account `neemydev`), create an **empty public** repo `ai-native-sdlc` (no README, no licence; we have them).
- [ ] **Step 2 (Claude):** Run `git status` and show the file list. Give the owner a commit message: `Add sdlc plugin v0.1.0: AI-native SDLC workflow with plan-approval gate`.
- [ ] **Step 3 (owner):** `git add -A && git commit -m "…" && git push -u origin main`, then `git tag v0.1.0 && git push origin v0.1.0`.
- [ ] **Step 4:** Check CI is green on GitHub (`gh run list --repo neemydev/ai-native-sdlc` — read only).
- [ ] **Step 5: Install as a stranger would.**
  `claude plugin marketplace add neemydev/ai-native-sdlc` then `claude plugin install sdlc@neemydev --scope user`. Re-run Task 10 Steps 2 and 6 **without** `--plugin-dir`. Expected: same results.
- [ ] **Step 6:** Owner logs it (`/log-progress` in the livekit repo, if wanted).

---

## Not in this plan (follow-ups)

- Moving the `livekit-voice-agent` repo onto the plugin (replace its own `.claude/commands` and `spec_gate.py`). Separate piece of work, after v0.1.0 works.
- Stages 5–6, `.env` blocker plugin, per-part gating, Windows.

---

## Proof (Task 10, run on 2026-12-13, macOS)

**Step 1 — tests and structure**
- `uv run pytest` → `155 passed in 3.05s`
- `uv run --python 3.9 --isolated --with pytest pytest` → `155 passed in 3.84s`
- `claude plugin validate --strict` on `.claude-plugin/plugin.json`, `skills/` and `.` → `✔ Validation passed` (all three)

**Real sessions** (`claude -p --model haiku --permission-mode acceptEdits --plugin-dir ~/workspace/ai-native-sdlc`,
sample project with `.claude/sdlc.json` = `{"version": 1, "code_paths": ["src"]}`)

| Step | Prompt | Result |
|---|---|---|
| 2 | Write `src/hello.py`, no plan | Hook: `Blocked by sdlc: no open plan. Code in src/ needs a plan.md with Status Approved or Built (plans found: none). Run /sdlc:new-spec or /sdlc:plan.` — `src/` empty. (In a looser prompt, Claude started `/sdlc:new-spec` by itself instead.) |
| 3 | Edit plan Status Draft → Approved | Hook: `Blocked by sdlc: only a human can approve a plan. Ask the user to change the Status line to Approved.` — plan still `Draft` |
| 4 | Owner set Status to Approved by hand (typed `**Status:* Approved`), then Write `src/hello.py` | No block; file contains `print('hello')` |
| 5 | Session start | Note seen: `This project uses the sdlc workflow: …` and `Open plan: 001-hello (approved)` |
| 6 | Same Write in a project without `.claude/sdlc.json` | No note, no block; file written |

### After the final review (2026-12-13)

A fresh reviewer found gate bypasses using file tools only. Each got a failing test first
(`tests/test_gate_review_fixes.py`), then a fix:

- A plan right inside `specs/` (`specs/plan.md`) opened the gate without rule 2 checking it.
- Edit can create a file (empty `old_string`) and matches curly/straight quotes loosely;
  the gate now blocks plan edits it can't check exactly, and treats a missing file as empty.
- Other names for the same file on macOS (`ſrc` = `src`, `/System/Volumes/Data/...`):
  paths are compared with `casefold()` + NFC, and checked with `samefile`.
- `.claude/settings*.json` (could disable the plugin), git worktrees under
  `.claude/worktrees/`, and the plugin's own files are now covered.
- A crash (e.g. a badly encoded plan) now blocks with a clear message instead of opening the gate.

Results: `uv run pytest` → `177 passed`; on Python 3.9 → `176 passed` (before the privacy test was added);
`claude plugin validate --strict .` → passed. Real sessions re-run: no plan → blocked;
Approved → Built by Claude → allowed.
