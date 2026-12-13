"""Shared test helpers for the sdlc plugin."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SCRIPTS = REPO / "scripts"

# Let tests import the hook helpers directly (scripts/ is not a package).
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))


def make_project(tmp_path: Path, code_paths=("src",), plans: dict | None = None,
                 config: bool = True) -> Path:
    """A fake project: .claude/sdlc.json plus specs/<key>/plan.md with a status line."""
    root = tmp_path / "project"
    root.mkdir(exist_ok=True)
    if config:
        (root / ".claude").mkdir(exist_ok=True)
        (root / ".claude" / "sdlc.json").write_text(
            json.dumps({"version": 1, "code_paths": list(code_paths)}))
    for folder, status in (plans or {}).items():
        plan = root / "specs" / folder / "plan.md"
        plan.parent.mkdir(parents=True, exist_ok=True)
        plan.write_text(f"# Plan: {folder}\n\n**Status:** {status}\n\n## Risks\nnone\n")
    return root


def run_hook(script: str, payload, root: Path, extra_env: dict | None = None) -> tuple[int, str, str]:
    """Run scripts/<script> like Claude Code does: JSON on stdin, project dir in env."""
    env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PLUGIN_ROOT"}
    env.update({"CLAUDE_PROJECT_DIR": str(root), **(extra_env or {})})
    stdin = payload if isinstance(payload, str) else json.dumps(payload)
    proc = subprocess.run([sys.executable, str(SCRIPTS / script)], input=stdin,
                          capture_output=True, text=True, env=env, timeout=20)
    return proc.returncode, proc.stdout, proc.stderr


def _path(root: Path, rel: str) -> str:
    return rel if rel.startswith("/") else str(root / rel)


def write_call(root: Path, rel: str, content: str = "x") -> dict:
    return {"tool_name": "Write", "cwd": str(root),
            "tool_input": {"file_path": _path(root, rel), "content": content}}


def edit_call(root: Path, rel: str, old: str, new: str, replace_all: bool = False) -> dict:
    return {"tool_name": "Edit", "cwd": str(root),
            "tool_input": {"file_path": _path(root, rel), "old_string": old,
                           "new_string": new, "replace_all": replace_all}}


def multiedit_call(root: Path, rel: str, edits: list[tuple[str, str]]) -> dict:
    return {"tool_name": "MultiEdit", "cwd": str(root),
            "tool_input": {"file_path": _path(root, rel),
                           "edits": [{"old_string": o, "new_string": n} for o, n in edits]}}
