#!/usr/bin/env python3
"""sdlc hook (PostToolUse): when a plan becomes Tested, suggest a fresh session.

A Tested plan means one piece of work is finished: a natural moment to save
the progress log and start the next piece of work with a clean context
(cheaper, and Claude stays focused). Claude can't run /clear itself, so the hook
asks Claude to suggest it to the user.

Says nothing unless the project has .claude/sdlc.json and the edit moved a
specs/**/plan.md Status line to Tested. Never blocks: always exits 0.
Output: JSON with hookSpecificOutput.additionalContext (added to Claude's context).
"""
from __future__ import annotations

import json
import sys

from sdlc_common import (
    is_plan_file,
    load_config,
    path_key,
    project_root,
    read_hook_input,
    read_status,
    relative_path,
    split_worktree,
)

NUDGE = ("sdlc: {plan} is now Tested, so this piece of work is done. "
         "Tell the user, in one or two short lines: run /sdlc:log-progress to save Done, Learned "
         "and Next, then /clear (or open a new chat) before the next piece of work. "
         "A fresh session is cheaper than one long session, and the next session starts from "
         "the progress log.")


def moved_to_tested(tool: str, tool_input: dict) -> bool:
    """Did this edit set a Status line to Tested?"""
    def changed(old, new) -> bool:
        return (isinstance(new, str) and read_status(new) == "tested"
                and not (isinstance(old, str) and read_status(old) == "tested"))

    if tool == "Write":
        return changed(None, tool_input.get("content"))
    if tool == "Edit":
        return changed(tool_input.get("old_string"), tool_input.get("new_string"))
    if tool == "MultiEdit":
        edits = tool_input.get("edits") or []
        return any(isinstance(e, dict) and changed(e.get("old_string"), e.get("new_string"))
                   for e in edits)
    return False


def nudge(hook_input: dict) -> str | None:
    """The text for Claude, or None."""
    tool_input = hook_input.get("tool_input") or {}
    raw = tool_input.get("file_path") if isinstance(tool_input, dict) else None
    if not isinstance(raw, str) or not raw:
        return None
    root = project_root(hook_input)
    if load_config(root) is None:
        return None
    rel = relative_path(root, raw)
    if rel is None:
        return None
    _, inner = split_worktree(rel)
    if not is_plan_file(path_key(inner)):
        return None
    if not moved_to_tested(hook_input.get("tool_name", ""), tool_input):
        return None
    return NUDGE.format(plan=inner)


def main() -> None:
    try:
        text = nudge(read_hook_input())
        if text:
            print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse",
                                                     "additionalContext": text}}))
    except Exception:  # a hint must never break the session
        pass
    sys.exit(0)


if __name__ == "__main__":
    main()
