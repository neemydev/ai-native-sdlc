#!/usr/bin/env python3
"""sdlc hook (PreToolUse): keep Claude away from .env files.

Why: .env files hold real secret keys. Claude never needs to see them;
the program loads them itself (for example with python-dotenv).

Blocked: reading, changing, searching or listing .env and .env.<anything>
(any case: macOS treats .ENV and .env as the same file), and any shell
command that names such a file.
Allowed: .env.example, .env.sample, .env.template (they hold key names only).

On whenever the project has .claude/sdlc.json. Only `"protect_env": false`
in that file turns it off, and only a human can edit that file.

Exit code 2 = block. The text on stderr is shown to Claude.
"""
from __future__ import annotations

import json
import re
import sys

from sdlc_common import path_key, project_root, protect_env_on, read_hook_input

SAFE_WORDS = frozenset({"example", "sample", "template"})

# Which tool_input fields hold a path or a file pattern, per tool.
# (Grep's "pattern" is the text to search for, so it is not checked.)
PATH_FIELDS = {
    "Read": ("file_path",),
    "Edit": ("file_path",),
    "Write": ("file_path",),
    "MultiEdit": ("file_path",),
    "NotebookEdit": ("notebook_path",),
    "Grep": ("path", "glob"),
    "Glob": ("pattern", "path"),
}

# A .env name inside a longer text, such as a shell command:
# .env, .env.local, .env*, at a word edge ("cat .env", "open('.env')", "$(<.env)").
ENV_IN_TEXT = re.compile(
    r"(?:^|[\s/'\"=<>(:`{,])(\.env(?:[.*?\-][\w.*?\-]*)?)(?=$|[\s'\";|&)<>`},])",
    re.IGNORECASE,
)

FILE_MESSAGE = ("Blocked by sdlc: '{name}' holds secret keys. Claude must not read, change "
                "or print it. Ask the user to do it, or use .env.example for key names.")
SHELL_MESSAGE = ("Blocked by sdlc: this command names a .env file, which holds secret keys. "
                 "Let the program load .env itself, or ask the user to run the command.")
ERROR_MESSAGE = ("Blocked by sdlc: the .env guard hit an error ({error}) on a call that mentions "
                 ".env, which holds secret keys. Tell the user.")


def is_secret_env_name(value: str) -> bool:
    """True for the last part of a path or pattern like .env, .env.local, .ENV, .env*.

    False for .env.example/.sample/.template, and for names that only start
    with the letters (.envrc, .environment).
    """
    name = path_key(value.replace("\\", "/").rstrip("/").rsplit("/", 1)[-1])
    if not name.startswith(".env"):
        return False
    rest = name[4:]
    if rest and (rest[0].isalnum() or rest[0] == "_"):
        return False
    return not (SAFE_WORDS & set(re.split(r"[.\-]", name)))


def names_secret_env(text: str) -> bool:
    """True if a longer text (a shell command, a glob) names a secret .env file."""
    return any(is_secret_env_name(m.group(1)) for m in ENV_IN_TEXT.finditer(text))


def check(hook_input: dict) -> str | None:
    """The block message, or None to allow."""
    tool = hook_input.get("tool_name", "")
    tool_input = hook_input.get("tool_input") or {}
    if not isinstance(tool_input, dict):
        return None
    if tool == "Bash":
        command = tool_input.get("command")
        if isinstance(command, str) and names_secret_env(command):
            return SHELL_MESSAGE
        return None
    for field in PATH_FIELDS.get(tool, ()):
        value = tool_input.get(field)
        if isinstance(value, str) and (is_secret_env_name(value) or names_secret_env(value)):
            name = value.replace("\\", "/").rstrip("/").rsplit("/", 1)[-1]
            return FILE_MESSAGE.format(name=name)
    return None


def main() -> None:
    hook_input = read_hook_input()
    try:
        if not protect_env_on(project_root(hook_input)):
            sys.exit(0)
        message = check(hook_input)
    except Exception as error:  # fail closed, but only when .env is mentioned at all
        text = json.dumps(hook_input.get("tool_input", ""), default=str).casefold()
        if ".env" not in text:
            sys.exit(0)
        message = ERROR_MESSAGE.format(error=type(error).__name__)
    if message:
        print(message, file=sys.stderr)
        sys.exit(2)
    sys.exit(0)


if __name__ == "__main__":
    main()
