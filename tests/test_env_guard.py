""".env guard (scripts/env_guard.py): Claude must not read, change or print secret files."""
import json

import pytest

from conftest import make_project, run_hook

GUARD = "env_guard.py"


def call(root, tool, **tool_input):
    return {"tool_name": tool, "cwd": str(root), "tool_input": tool_input}


def assert_blocked(result):
    code, _, err = result
    assert code == 2, err
    # The message proves the guard ran (a missing script also exits 2).
    assert "Blocked by sdlc" in err
    assert "secret keys" in err


def assert_allowed(result):
    code, _, err = result
    assert code == 0, err


SECRET_CALLS = [
    ("Read", {"file_path": "{root}/.env"}),
    ("Read", {"file_path": "{root}/.env.local"}),
    ("Read", {"file_path": "{root}/config/.env.production"}),
    ("Read", {"file_path": "{root}/.ENV"}),                      # macOS ignores case
    ("Read", {"file_path": "{root}/.Env.Local"}),
    ("Read", {"file_path": "/somewhere/else/.env"}),             # secrets outside the project too
    ("Edit", {"file_path": "{root}/.env", "old_string": "A=1", "new_string": "A=2"}),
    ("Write", {"file_path": "{root}/.env.local", "content": "A=1"}),
    ("MultiEdit", {"file_path": "{root}/.env", "edits": []}),
    ("NotebookEdit", {"notebook_path": "{root}/.env", "new_source": "x"}),
    ("Grep", {"pattern": "KEY", "path": "{root}/.env"}),
    ("Grep", {"pattern": "KEY", "glob": ".env*"}),
    ("Grep", {"pattern": "KEY", "glob": "**/.env.local"}),
    ("Glob", {"pattern": "**/.env*"}),
    ("Glob", {"pattern": ".env"}),
]


@pytest.mark.parametrize("tool,tool_input", SECRET_CALLS)
def test_file_tools_on_secret_env_are_blocked(tmp_path, tool, tool_input):
    root = make_project(tmp_path)
    tool_input = {k: v.replace("{root}", str(root)) if isinstance(v, str) else v
                  for k, v in tool_input.items()}
    assert_blocked(run_hook(GUARD, call(root, tool, **tool_input), root))


SAFE_CALLS = [
    ("Read", {"file_path": "{root}/.env.example"}),
    ("Read", {"file_path": "{root}/.env.sample"}),
    ("Read", {"file_path": "{root}/.env.template"}),
    ("Write", {"file_path": "{root}/.env.example", "content": "OPENAI_API_KEY="}),
    ("Read", {"file_path": "{root}/src/config.py"}),
    ("Read", {"file_path": "{root}/.envrc"}),
    ("Read", {"file_path": "{root}/.venv/lib/site.py"}),
    ("Read", {"file_path": "{root}/environment.yml"}),
    ("Grep", {"pattern": "load_dotenv", "path": "{root}/src"}),
    ("Grep", {"pattern": "KEY", "glob": "*.py"}),
    ("Glob", {"pattern": "**/*.py"}),
    ("Glob", {"pattern": ".env.example"}),
]


@pytest.mark.parametrize("tool,tool_input", SAFE_CALLS)
def test_normal_and_example_files_are_allowed(tmp_path, tool, tool_input):
    root = make_project(tmp_path)
    tool_input = {k: v.replace("{root}", str(root)) if isinstance(v, str) else v
                  for k, v in tool_input.items()}
    assert_allowed(run_hook(GUARD, call(root, tool, **tool_input), root))


@pytest.mark.parametrize("command", [
    "cat .env",
    "cat ./.env.local",
    "source .env",
    "grep KEY .env",
    "less config/.env.production",
    "cat .ENV",
    "cat .env*",
    "echo $(<.env)",
    "cp .env /tmp/x",
    "python -c \"open('.env').read()\"",
])
def test_shell_commands_naming_secret_env_are_blocked(tmp_path, command):
    root = make_project(tmp_path)
    assert_blocked(run_hook(GUARD, call(root, "Bash", command=command), root))


@pytest.mark.parametrize("command", [
    "uv run pytest",
    "cat .env.example",
    "cp .env.example .env.sample",
    "python -m venv .venv",
    "python -c 'import os; print(os.environ)'",
    "pip install python-dotenv",
    "direnv allow .envrc",
    "ls -la",
])
def test_normal_shell_commands_are_allowed(tmp_path, command):
    root = make_project(tmp_path)
    assert_allowed(run_hook(GUARD, call(root, "Bash", command=command), root))


def test_no_config_means_guard_is_off(tmp_path):
    root = make_project(tmp_path, config=False)
    assert_allowed(run_hook(GUARD, call(root, "Read", file_path=str(root / ".env")), root))


def test_protect_env_false_turns_guard_off(tmp_path):
    root = make_project(tmp_path)
    (root / ".claude" / "sdlc.json").write_text(
        json.dumps({"version": 1, "code_paths": ["src"], "protect_env": False}))
    assert_allowed(run_hook(GUARD, call(root, "Read", file_path=str(root / ".env")), root))
    assert_allowed(run_hook(GUARD, call(root, "Bash", command="cat .env"), root))


@pytest.mark.parametrize("value", [True, "false", 0, None])
def test_only_exact_false_turns_guard_off(tmp_path, value):
    root = make_project(tmp_path)
    (root / ".claude" / "sdlc.json").write_text(
        json.dumps({"version": 1, "code_paths": ["src"], "protect_env": value}))
    assert_blocked(run_hook(GUARD, call(root, "Read", file_path=str(root / ".env")), root))


def test_broken_config_keeps_guard_on(tmp_path):
    # A safety guard fails closed: a config file that exists but can't be read keeps it on.
    root = make_project(tmp_path)
    (root / ".claude" / "sdlc.json").write_text("{not json")
    assert_blocked(run_hook(GUARD, call(root, "Read", file_path=str(root / ".env")), root))


def test_bad_stdin_is_allowed(tmp_path):
    root = make_project(tmp_path)
    assert_allowed(run_hook(GUARD, "not json", root))


def test_other_tools_are_allowed(tmp_path):
    root = make_project(tmp_path)
    assert_allowed(run_hook(GUARD, call(root, "WebFetch", url="https://example.com/.env"), root))
