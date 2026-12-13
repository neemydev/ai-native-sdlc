#!/usr/bin/env python3
"""sdlc hook (PreCompact): tell the compaction summary what to keep.

Compacting squeezes a long conversation into a summary and loses detail.
For a PreCompact hook, Claude Code uses plain stdout (exit 0) as instructions
for that summary. So instead of nagging, we make the summary keep what the
sdlc workflow needs: the open plan, the current step, the last test result,
and decisions that are not written in a file yet.

Prints nothing unless the project has .claude/sdlc.json.
Never blocks compaction: always exits 0.
"""
from __future__ import annotations

import sys

from sdlc_common import OPEN_STATUSES, find_plans, load_config, plan_file, project_root, read_hook_input

MAX_PLANS = 3


def build_notes(root) -> str:
    open_plans = [plan_file(n) for n, s in find_plans(root).items() if s in OPEN_STATUSES]
    plans = ", ".join(open_plans[:MAX_PLANS]) or "none"
    return "\n".join([
        "This project uses the sdlc workflow (intent → spec → plan → build → test → progress log).",
        "In the summary, keep:",
        f"- the open plan file(s): {plans}, with their Status;",
        "- which step of the plan we are on, and what is left to do;",
        "- the last test command that was run, and whether it passed;",
        "- every decision the user made that is not yet written in a spec, plan.md or progress/log.md.",
        "Drop file contents and old tool output: they can be read again from disk.",
    ])


def main() -> None:
    try:
        root = project_root(read_hook_input())
        if load_config(root) is not None:
            print(build_notes(root))
    except Exception:  # never block or break compaction
        pass
    sys.exit(0)


if __name__ == "__main__":
    main()
