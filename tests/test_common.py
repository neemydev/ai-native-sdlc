"""Shared helpers in scripts/sdlc_common.py."""
from __future__ import annotations

import io
import json

import pytest

from sdlc_common import (
    OPEN_STATUSES,
    find_plans,
    find_requirements,
    in_code_paths,
    latest_next_lines,
    load_config,
    read_hook_input,
    read_status,
    relative_path,
)


def write_config(root, data) -> None:
    (root / ".claude").mkdir(parents=True, exist_ok=True)
    text = data if isinstance(data, str) else json.dumps(data)
    (root / ".claude" / "sdlc.json").write_text(text)


def write_plan(root, folder: str, status: str | None) -> None:
    plan = root / "specs" / folder / "plan.md"
    plan.parent.mkdir(parents=True, exist_ok=True)
    line = f"**Status:** {status}\n" if status else "no status line\n"
    plan.write_text(f"# Plan\n\n{line}")


# ---------- reading hook input ----------

def test_read_hook_input_empty_is_empty_dict():
    assert read_hook_input(io.StringIO("")) == {}


def test_read_hook_input_not_json_is_empty_dict():
    assert read_hook_input(io.StringIO("not json")) == {}


def test_read_hook_input_parses_json():
    assert read_hook_input(io.StringIO('{"tool_name": "Write"}')) == {"tool_name": "Write"}


# ---------- config ----------

def test_open_statuses():
    assert OPEN_STATUSES == frozenset({"approved", "built"})


def test_load_config_missing_returns_none(tmp_path):
    assert load_config(tmp_path) is None


def test_load_config_invalid_json_returns_none(tmp_path):
    write_config(tmp_path, "{nope")
    assert load_config(tmp_path) is None


def test_load_config_not_a_dict_returns_none(tmp_path):
    write_config(tmp_path, "[1, 2]")
    assert load_config(tmp_path) is None


def test_load_config_code_paths_not_list_returns_none(tmp_path):
    write_config(tmp_path, {"code_paths": "src"})
    assert load_config(tmp_path) is None


def test_load_config_code_paths_with_non_string_returns_none(tmp_path):
    write_config(tmp_path, {"code_paths": ["src", 3]})
    assert load_config(tmp_path) is None


def test_load_config_normalizes_paths(tmp_path):
    write_config(tmp_path, {"version": 1, "code_paths": ["./src/", "tests", "main.py", ".", ""]})
    assert load_config(tmp_path)["code_paths"] == ["src", "tests", "main.py"]


# ---------- paths ----------

@pytest.mark.parametrize("rel,expected", [
    ("src/app.py", True),
    ("src", True),
    ("src/deep/er/x.py", True),
    ("main.py", True),
    ("srcfoo/x.py", False),
    ("docs/a.md", False),
    ("specs/001-x/plan.md", False),
    ("progress/log.md", False),
    (".claude/sdlc.json", False),
])
def test_in_code_paths(rel, expected):
    assert in_code_paths(rel, ["src", "main.py"]) is expected


def test_in_code_paths_never_gates_workflow_folders():
    assert in_code_paths("specs/a/plan.md", ["specs"]) is False
    assert in_code_paths("progress/log.md", ["progress"]) is False
    assert in_code_paths(".claude/rules/sdlc.md", [".claude"]) is False


def test_relative_path_resolves_dotdot(tmp_path):
    assert relative_path(tmp_path, str(tmp_path / "src/../specs/p.md")) == "specs/p.md"


def test_relative_path_outside_root_is_none(tmp_path):
    assert relative_path(tmp_path, "/etc/hosts") is None


def test_relative_path_accepts_relative_input(tmp_path):
    assert relative_path(tmp_path, "src/a.py") == "src/a.py"


def test_relative_path_escaping_with_dotdot_is_none(tmp_path):
    assert relative_path(tmp_path, "../elsewhere/a.py") is None


# ---------- status lines ----------

@pytest.mark.parametrize("line,expected", [
    ("**Status:** Approved", "approved"),
    ("Status: built", "built"),
    ("**Status**: Tested  <!-- x -->", "tested"),
    ("- **Status:** Draft", "draft"),
    ("no status here", None),
])
def test_read_status(line, expected):
    assert read_status(f"# Plan\n\n{line}\n") == expected


def test_read_status_uses_first_status_line():
    assert read_status("**Status:** Draft\n\n**Status:** Built\n") == "draft"


# ---------- plans ----------

def test_find_plans_flat_and_grouped(tmp_path):
    write_plan(tmp_path, "001-a", "Tested")
    write_plan(tmp_path, "web/002-b", "Built")
    write_plan(tmp_path, "003-c", None)
    assert find_plans(tmp_path) == {"001-a": "tested", "003-c": "missing", "web/002-b": "built"}


def test_find_plans_ignores_templates_folder(tmp_path):
    write_plan(tmp_path, "_templates", "Approved")
    write_plan(tmp_path, "001-a", "Draft")
    assert find_plans(tmp_path) == {"001-a": "draft"}


def test_find_plans_no_specs_folder(tmp_path):
    assert find_plans(tmp_path) == {}


# ---------- progress log ----------

LOG = """# Progress Log

Newest entry at the top.

---

## 2026-12-13 — newest

**Done**
- built things

**Next**
- a
- b
- c
- d

---

## 2026-12-01 — older

**Next**
- old
"""


def test_latest_next_lines(tmp_path):
    (tmp_path / "progress").mkdir()
    (tmp_path / "progress" / "log.md").write_text(LOG)
    assert latest_next_lines(tmp_path) == ["- a", "- b", "- c"]


def test_latest_next_lines_custom_limit(tmp_path):
    (tmp_path / "progress").mkdir()
    (tmp_path / "progress" / "log.md").write_text(LOG)
    assert latest_next_lines(tmp_path, limit=5) == ["- a", "- b", "- c", "- d"]


def test_latest_next_lines_no_log(tmp_path):
    assert latest_next_lines(tmp_path) == []


def test_in_code_paths_ignores_case():
    assert in_code_paths("SRC/App.py", ["src"]) is True
    assert in_code_paths("Specs/a/plan.md", ["specs"]) is False


def test_find_requirements(tmp_path):
    assert find_requirements(tmp_path) == []
    req = tmp_path / "specs" / "requirements"
    req.mkdir(parents=True)
    (req / "rag-chatbot.md").write_text("# Requirements")
    (req / "a.md").write_text("# Requirements")
    (req / "notes.txt").write_text("x")
    (req / "old").mkdir()
    (req / "old" / "b.md").write_text("x")
    assert find_requirements(tmp_path) == ["specs/requirements/a.md",
                                           "specs/requirements/rag-chatbot.md"]
