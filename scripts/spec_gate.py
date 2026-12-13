#!/usr/bin/env python3
"""sdlc hook (PreToolUse): no code without a plan a human approved.

Does nothing unless the project has .claude/sdlc.json.

Rule 1 - code gate: a file inside one of code_paths may only be created or
         edited while some plan.md under specs/ has Status Approved or Built.
Rule 2 - plan status moves in order, and only a human approves (see below).
Rule 3 - once .claude/sdlc.json exists, only a human edits it. The same goes for
         Claude Code's own settings files, which could switch the plugin off,
         and for the plugin's own files.

Git worktrees under .claude/worktrees/<name>/ follow the same rules.
Paths are compared the way the file system does (see path_key).

Exit code 2 = block. The text on stderr is shown to Claude.
Note: this watches Claude's file tools (Edit/Write/...), not shell commands.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

from sdlc_common import (
    CONFIG_REL,
    OPEN_STATUSES,
    find_plans,
    in_code_paths,
    load_config,
    path_key,
    project_root,
    read_hook_input,
    read_status,
    read_text,
    relative_path,
)

FILE_TOOLS = ("Edit", "Write", "MultiEdit", "NotebookEdit")
SETTINGS_FILES = (".claude/settings.json", ".claude/settings.local.json")

# Rule 2. "before" is NEW_FILE when the plan does not exist yet; an existing
# plan with no status line has before None. Unchanged status is always allowed.
NEW_FILE = "new"
ALLOWED_MOVES = frozenset({(NEW_FILE, "draft"), ("approved", "built"), ("built", "tested")})
NEXT_STEP = {
    NEW_FILE: "Draft",
    "draft": "Approved (by the user)",
    "approved": "Built",
    "built": "Tested",
    "tested": "none (start a new plan)",
}
HUMAN_ONLY = ("Blocked by sdlc: only a human can approve a plan. "
              "Ask the user to change the Status line to Approved.")
CANT_CHECK = ("Blocked by sdlc: could not check this plan edit (the text to replace was not "
              "found exactly). Read plan.md again and use its exact text.")


def text_after(tool: str, tool_input: dict, current: str | None) -> str | None:
    """The plan's text after this tool call, or None if we can't be sure.

    A missing file counts as empty text: Edit with an empty old_string creates a file.
    """
    if tool == "Write":
        content = tool_input.get("content")
        return content if isinstance(content, str) else None
    if tool == "Edit":
        edits = [tool_input]
    elif tool == "MultiEdit":
        edits = tool_input.get("edits") or []
    else:
        return None
    text = current or ""
    for edit in edits:
        old, new = edit.get("old_string"), edit.get("new_string")
        if not isinstance(old, str) or not isinstance(new, str):
            return None
        if old == "":
            if text:
                return None  # Edit won't insert into a non-empty file this way
            text = new
            continue
        # Exact match only. Edit itself matches loosely (curly = straight quotes),
        # so "not found here" does not mean "the edit will fail".
        if old not in text:
            return None
        text = text.replace(old, new) if edit.get("replace_all") else text.replace(old, new, 1)
    return text


def is_plan_file(key: str) -> bool:
    """key is a path_key'd path relative to its root."""
    parts = key.split("/")
    return len(parts) >= 2 and parts[0] == "specs" and parts[-1] == "plan.md"


def check_plan_status(tool: str, tool_input: dict, path: Path) -> str | None:
    """Rule 2."""
    if tool not in ("Write", "Edit", "MultiEdit"):
        return None  # NotebookEdit only edits .ipynb files
    try:
        current = read_text(path)
    except OSError:
        current = None
    after_text = text_after(tool, tool_input, current)
    if after_text is None:
        return CANT_CHECK
    before = NEW_FILE if current is None else read_status(current)
    after = read_status(after_text)
    if before == after or (before, after) in ALLOWED_MOVES:
        return None
    if after == "approved":
        return HUMAN_ONLY

    def label(s: str | None) -> str:
        return "new file" if s == NEW_FILE else (s or "no status")

    return (f"Blocked by sdlc: plan status can't go from {label(before)} to {label(after)}. "
            f"Allowed next step: {NEXT_STEP.get(before, 'Draft')}.")


def check_code_gate(rel: str, plan_roots: list[Path], code_paths: list[str]) -> str | None:
    """Rule 1. rel is relative to the root the code lives in."""
    if not in_code_paths(rel, code_paths):
        return None
    plans: dict[str, str] = {}
    for plan_root in plan_roots:
        plans.update(find_plans(plan_root))
    if any(status in OPEN_STATUSES for status in plans.values()):
        return None
    top = next(cp for cp in code_paths if in_code_paths(rel, [cp]))
    found = ", ".join(f"{name}={status}" for name, status in plans.items()) or "none"
    return (
        f"Blocked by sdlc: no open plan. Code in {top}/ needs a plan.md with Status "
        f"Approved or Built (plans found: {found}). Run /sdlc:new-spec or /sdlc:plan."
    )


def split_worktree(rel: str) -> tuple[str, str]:
    """'.claude/worktrees/w1/src/a.py' -> ('.claude/worktrees/w1', 'src/a.py')."""
    parts = rel.split("/")
    if len(parts) >= 4 and path_key(parts[0]) == ".claude" and path_key(parts[1]) == "worktrees":
        return "/".join(parts[:3]), "/".join(parts[3:])
    return "", rel


def touches_plugin(raw: str, root: Path) -> bool:
    """True when the file is one of this plugin's own files (outside the project)."""
    plugin = os.environ.get("CLAUDE_PLUGIN_ROOT")
    if not plugin:
        return False
    plugin_root = Path(plugin).resolve()
    if relative_path(root, str(plugin_root)) is not None:
        return False  # working on the plugin's own repo: normal project rules apply
    return relative_path(plugin_root, raw) is not None


def check(hook_input: dict, root: Path, config: dict) -> str | None:
    """The block message, or None to allow."""
    tool = hook_input.get("tool_name")
    if tool not in FILE_TOOLS:
        return None
    tool_input = hook_input.get("tool_input") or {}
    raw = tool_input.get("file_path") or tool_input.get("notebook_path")
    if not isinstance(raw, str) or not raw:
        return None

    if touches_plugin(raw, root):
        return "Blocked by sdlc: only a human changes the sdlc plugin's own files."

    rel = relative_path(root, raw)
    if rel is None:
        return None  # outside this project

    prefix, inner = split_worktree(rel)
    base = root / prefix if prefix else root
    key = path_key(inner)

    if key == CONFIG_REL and (base / CONFIG_REL).exists():  # Rule 3
        return "Blocked by sdlc: only a human edits .claude/sdlc.json."
    if key in SETTINGS_FILES:
        return ("Blocked by sdlc: only a human edits Claude Code settings while the sdlc "
                "workflow is on. Tell the user what to change.")

    if is_plan_file(key):  # Rule 2
        return check_plan_status(tool, tool_input, base / inner)

    plan_roots = [root, base] if prefix else [root]
    return check_code_gate(inner, plan_roots, config["code_paths"])


def main() -> None:
    hook_input = read_hook_input()
    root = project_root(hook_input)
    config = load_config(root)
    if config is None:
        sys.exit(0)  # workflow is off in this project
    try:
        message = check(hook_input, root, config)
    except Exception as error:  # a crash must not open the gate
        message = (f"Blocked by sdlc: the plan gate hit an error ({type(error).__name__}: {error}). "
                   "Tell the user. They can fix it, or delete .claude/sdlc.json to turn the gate off.")
    if message:
        print(message, file=sys.stderr)
        sys.exit(2)
    sys.exit(0)


if __name__ == "__main__":
    main()
