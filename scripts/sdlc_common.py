"""Shared helpers for the sdlc plugin hooks.

Standard library only. Every function is safe to call in any project:
when something is missing or broken, it returns an "empty" answer
(None, {}, []) instead of raising.
"""
from __future__ import annotations

import json
import os
import re
import sys
import unicodedata
from pathlib import Path

CONFIG_REL = ".claude/sdlc.json"

# Plan statuses that let code be written ("open" plans).
OPEN_STATUSES = frozenset({"approved", "built"})

# Folders the code gate never guards, whatever code_paths says.
WORKFLOW_FOLDERS = ("specs", "progress", ".claude")

# Loose match for a status line: "**Status:** Draft", "Status: built", "- **Status**: Tested".
STATUS_LINE = re.compile(r"^\W*Status\W*([A-Za-z]+)", re.IGNORECASE | re.MULTILINE)


def path_key(s: str) -> str:
    """A path written the way the file system compares it.

    macOS and Windows ignore case, and macOS also treats some different letters as
    the same (for example the long s "\u017f" is "s"). casefold() covers both;
    NFC makes accented letters compare the same however they were typed.
    """
    return unicodedata.normalize("NFC", s).casefold()


def read_text(path: Path) -> str:
    """File text; bad bytes become \ufffd instead of raising."""
    return path.read_text(encoding="utf-8", errors="replace")


def read_hook_input(stream=None) -> dict:
    """Parse the JSON Claude Code sends on stdin. {} if empty or not JSON."""
    stream = sys.stdin if stream is None else stream
    try:
        data = json.loads(stream.read() or "null")
    except (ValueError, OSError):
        return {}
    return data if isinstance(data, dict) else {}


def project_root(hook_input: dict) -> Path:
    """The project folder: CLAUDE_PROJECT_DIR, else the hook's cwd, else os.getcwd()."""
    raw = os.environ.get("CLAUDE_PROJECT_DIR") or hook_input.get("cwd") or os.getcwd()
    return Path(raw).resolve()


def normalize_code_path(p: str) -> str:
    """'./src/' -> 'src'. Returns '' for '.' or ''."""
    p = p.strip().replace("\\", "/")
    while p.startswith("./"):
        p = p[2:]
    p = p.strip("/")
    return "" if p == "." else p


def load_config(root: Path) -> dict | None:
    """Read .claude/sdlc.json. None means "workflow is off here"."""
    try:
        data = json.loads((root / CONFIG_REL).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict):
        return None
    paths = data.get("code_paths", [])
    if not isinstance(paths, list) or not all(isinstance(p, str) for p in paths):
        return None
    cleaned = [normalize_code_path(p) for p in paths]
    data["code_paths"] = [p for p in cleaned if p]
    return data


def protect_env_on(root: Path) -> bool:
    """Is the .env guard on? On whenever .claude/sdlc.json exists.

    Only an exact `"protect_env": false` turns it off. A config file that exists
    but can't be read keeps it on: a safety guard fails closed.
    """
    path = root / CONFIG_REL
    if not path.is_file():
        return False
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return True
    return not (isinstance(data, dict) and data.get("protect_env") is False)


def relative_path(root: Path, raw: str) -> str | None:
    """A file path (absolute or relative to root) as a POSIX path inside root, or None.

    If the text of the path is outside root, we also check whether one of its folders
    is the project folder under another name (macOS firmlinks like /System/Volumes/Data).
    """
    path = Path(os.path.expanduser(raw))
    if not path.is_absolute():
        path = root / path
    path = path.resolve()
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        pass
    for ancestor in path.parents:
        try:
            if ancestor.exists() and os.path.samefile(ancestor, root):
                return path.relative_to(ancestor).as_posix()
        except OSError:
            continue
    return None


def in_code_paths(rel: str, code_paths: list[str]) -> bool:
    """True when rel is one of the guarded code paths (or inside one).

    Compared with path_key: on macOS "SRC/app.py" is the same file as "src/app.py".
    """
    rel = path_key(rel)
    if rel.split("/", 1)[0] in WORKFLOW_FOLDERS:
        return False
    return any(rel == path_key(cp) or rel.startswith(path_key(cp) + "/") for cp in code_paths)


def read_status(text: str) -> str | None:
    """The first status word in a file, lower-cased, or None."""
    found = STATUS_LINE.search(text)
    return found.group(1).lower() if found else None


def plan_file(key: str) -> str:
    """A find_plans() key as the plan's path: '001-a' -> 'specs/001-a/plan.md'."""
    return "specs/plan.md" if key == "plan.md" else f"specs/{key}/plan.md"


def is_plan_file(key: str) -> bool:
    """key is a path_key'd path relative to its root."""
    parts = key.split("/")
    return len(parts) >= 2 and parts[0] == "specs" and parts[-1] == "plan.md"


def split_worktree(rel: str) -> tuple[str, str]:
    """'.claude/worktrees/w1/src/a.py' -> ('.claude/worktrees/w1', 'src/a.py')."""
    parts = rel.split("/")
    if len(parts) >= 4 and path_key(parts[0]) == ".claude" and path_key(parts[1]) == "worktrees":
        return "/".join(parts[:3]), "/".join(parts[3:])
    return "", rel


def find_plans(root: Path) -> dict[str, str]:
    """Every plan.md under specs/ -> its status ('missing' if no status line).

    Keys are folders relative to specs/ (e.g. '001-login', 'web/001-login');
    a plan right inside specs/ is listed as 'plan.md'. The file name is compared
    with path_key, like the gate does. Folders starting with '_' are skipped.
    """
    specs = root / "specs"
    plans: dict[str, str] = {}
    if not specs.is_dir():
        return plans
    for folder, dirs, files in os.walk(specs):
        dirs[:] = [d for d in dirs if not d.startswith("_")]
        for name in files:
            if path_key(name) != "plan.md":
                continue
            plan = Path(folder) / name
            try:
                status = read_status(read_text(plan))
            except OSError:
                continue
            key = plan.parent.relative_to(specs).as_posix()
            plans["plan.md" if key == "." else key] = status or "missing"
    return dict(sorted(plans.items()))


def find_requirements(root: Path) -> list[str]:
    """Requirements documents: the .md files right inside specs/requirements/.

    Returned as sorted POSIX paths relative to root, e.g. ['specs/requirements/rag-chatbot.md'].
    [] when the folder is missing or can't be read.
    """
    folder = root / "specs" / "requirements"
    try:
        names = [p.name for p in folder.iterdir() if p.is_file() and p.suffix.lower() == ".md"]
    except OSError:
        return []
    return sorted(f"specs/requirements/{n}" for n in names)


def latest_next_lines(root: Path, limit: int = 3) -> list[str]:
    """Bullet lines under the first **Next** heading of progress/log.md."""
    try:
        lines = read_text(root / "progress" / "log.md").splitlines()
    except OSError:
        return []
    found: list[str] = []
    inside = False
    for line in lines:
        stripped = line.strip()
        if not inside:
            if stripped.lower().startswith("**next**"):
                inside = True
            continue
        if stripped.startswith(("- ", "* ")):
            found.append(stripped)
            if len(found) >= limit:
                break
        elif stripped == "" and not found:
            continue
        else:
            break
    return found
