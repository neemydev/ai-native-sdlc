#!/usr/bin/env python3
"""sdlc hook (SessionStart): a short "where we are" note for Claude.

Prints nothing unless the project has .claude/sdlc.json.
Whatever is printed on stdout is added to Claude's context at session start.
Written as plain facts, kept short (well under the hook output limit).
"""
from __future__ import annotations

import sys
from pathlib import Path

from sdlc_common import (
    OPEN_STATUSES,
    find_plans,
    find_requirements,
    plan_file,
    latest_next_lines,
    load_config,
    project_root,
    protect_env_on,
    read_hook_input,
)

MAX_PLAN_LINES = 3


def build_note(root: Path, config: dict, source: str = "startup") -> str:
    code = ", ".join(config["code_paths"]) or "(no folders set)"
    lines = []
    if source == "compact":
        lines.append("This session was just compacted, so details may be missing: re-read the open "
                     "plan.md before you continue, and at the next natural stop suggest "
                     "/sdlc:log-progress, then /clear for a fresh session.")
    lines += [
        "This project uses the sdlc workflow: intent → spec → plan → build → test → progress log.",
        f"Code in {code} needs a plan.md that a human approved (Status Approved or Built).",
        "Code that uses a library or outside service is checked against its current docs, not memory.",
        'Only the user sets a plan to Approved. "Done" needs real test output.',
    ]
    if protect_env_on(root):
        lines.append(".env files hold secret keys: never read, change or print them (.env.example is fine).")
    open_plans = [(n, s) for n, s in find_plans(root).items() if s in OPEN_STATUSES]
    if open_plans:
        lines += [f"Open plan: {n} ({s}). Start by reading {plan_file(n)}."
                  for n, s in open_plans[:MAX_PLAN_LINES]]
        if len(open_plans) > MAX_PLAN_LINES:
            lines.append(f"…and {len(open_plans) - MAX_PLAN_LINES} more open plans.")
    else:
        lines.append("Open plan: none.")
    docs = find_requirements(root)
    if docs:
        lines.append(f"Requirements: {', '.join(docs)} (see Build order).")
    next_lines = latest_next_lines(root)
    if next_lines:
        lines.append('Last progress "Next":')
        lines += next_lines
    lines.append("Full rules: the sdlc:workflow skill. Overview: /sdlc:status.")
    return "\n".join(lines)


def main() -> None:
    try:
        hook_input = read_hook_input()
        root = project_root(hook_input)
        config = load_config(root)
        if config is not None:
            source = hook_input.get("source")
            print(build_note(root, config, source if isinstance(source, str) else "startup"))
    except Exception:  # never break a session start
        pass
    sys.exit(0)


if __name__ == "__main__":
    main()
