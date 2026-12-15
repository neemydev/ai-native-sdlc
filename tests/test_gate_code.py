"""spec_gate.py rule 1 (code gate) and rule 3 (settings file)."""
import pytest

from conftest import edit_call, make_project, run_hook, write_call

GATE = "spec_gate.py"


def test_no_config_allows_everything(tmp_path):
    root = make_project(tmp_path, config=False)
    assert run_hook(GATE, write_call(root, "src/app.py"), root) == (0, "", "")


def test_broken_config_allows(tmp_path):
    root = make_project(tmp_path)
    (root / ".claude" / "sdlc.json").write_text("{")
    code, _, _ = run_hook(GATE, write_call(root, "src/app.py"), root)
    assert code == 0


def test_empty_stdin_allows(tmp_path):
    root = make_project(tmp_path)
    code, _, _ = run_hook(GATE, "", root)
    assert code == 0


def test_code_blocked_when_no_plans(tmp_path):
    root = make_project(tmp_path)
    code, _, err = run_hook(GATE, write_call(root, "src/app.py"), root)
    assert code == 2
    assert err.startswith("Blocked by sdlc: no open plan.")
    assert "Code in src/" in err
    assert "plans found: none" in err
    assert "/sdlc:new-spec" in err


@pytest.mark.parametrize("status", ["Draft", "Tested"])
def test_code_blocked_when_no_open_plan(tmp_path, status):
    root = make_project(tmp_path, plans={"001-x": status})
    code, _, err = run_hook(GATE, write_call(root, "src/app.py"), root)
    assert code == 2
    assert f"001-x={status.lower()}" in err


@pytest.mark.parametrize("status", ["Approved", "Built"])
def test_code_allowed_with_open_plan(tmp_path, status):
    root = make_project(tmp_path, plans={"001-x": status})
    code, _, _ = run_hook(GATE, write_call(root, "src/app.py"), root)
    assert code == 0


def test_any_open_plan_opens_gate(tmp_path):
    root = make_project(tmp_path, plans={"001-a": "Tested", "web/002-b": "Built"})
    code, _, _ = run_hook(GATE, write_call(root, "src/app.py"), root)
    assert code == 0


@pytest.mark.parametrize("rel", ["README.md", "docs/x.md", "specs/001-x/spec.md",
                                 "progress/log.md", "CLAUDE.md"])
def test_non_code_files_allowed(tmp_path, rel):
    root = make_project(tmp_path)
    code, _, _ = run_hook(GATE, write_call(root, rel), root)
    assert code == 0


def test_file_outside_project_allowed(tmp_path):
    root = make_project(tmp_path)
    code, _, _ = run_hook(GATE, write_call(root, str(tmp_path / "other" / "x.py")), root)
    assert code == 0


def test_relative_path_is_gated(tmp_path):
    root = make_project(tmp_path)
    payload = write_call(root, "src/app.py")
    payload["tool_input"]["file_path"] = "src/app.py"
    code, _, _ = run_hook(GATE, payload, root)
    assert code == 2


def test_notebook_edit_is_gated(tmp_path):
    root = make_project(tmp_path)
    payload = {"tool_name": "NotebookEdit", "cwd": str(root),
               "tool_input": {"notebook_path": str(root / "src" / "n.ipynb"), "new_source": "x"}}
    code, _, _ = run_hook(GATE, payload, root)
    assert code == 2


def test_other_tools_ignored(tmp_path):
    root = make_project(tmp_path)
    payload = {"tool_name": "Read", "cwd": str(root),
               "tool_input": {"file_path": str(root / "src" / "app.py")}}
    assert run_hook(GATE, payload, root)[0] == 0


def test_config_without_specs_folder_does_not_crash(tmp_path):
    root = make_project(tmp_path)
    assert run_hook(GATE, write_call(root, "src/app.py"), root)[0] == 2
    assert run_hook(GATE, write_call(root, "README.md"), root)[0] == 0


def test_dotdot_into_code_is_gated(tmp_path):
    root = make_project(tmp_path)
    code, _, _ = run_hook(GATE, write_call(root, "docs/../src/app.py"), root)
    assert code == 2


def test_editing_existing_config_blocked(tmp_path):
    root = make_project(tmp_path, plans={"001-x": "Built"})
    payload = edit_call(root, ".claude/sdlc.json", '"src"', '"nothing"')
    code, _, err = run_hook(GATE, payload, root)
    assert code == 2
    assert err.strip() == "Blocked by sdlc: only a human edits .claude/sdlc.json."


def test_overwriting_existing_config_blocked(tmp_path):
    root = make_project(tmp_path)
    payload = write_call(root, ".claude/sdlc.json", '{"version": 1, "code_paths": []}')
    assert run_hook(GATE, payload, root)[0] == 2


def test_creating_config_allowed(tmp_path):
    root = make_project(tmp_path, config=False)
    payload = write_call(root, ".claude/sdlc.json", '{"version": 1, "code_paths": ["src"]}')
    assert run_hook(GATE, payload, root)[0] == 0


def test_config_name_in_other_case_blocked(tmp_path):
    # macOS and Windows ignore case, so .claude/SDLC.json is the same file.
    root = make_project(tmp_path)
    payload = write_call(root, ".claude/SDLC.json", '{"version": 1, "code_paths": []}')
    assert run_hook(GATE, payload, root)[0] == 2


def test_code_path_in_other_case_gated(tmp_path):
    root = make_project(tmp_path)
    assert run_hook(GATE, write_call(root, "SRC/app.py"), root)[0] == 2


@pytest.mark.parametrize("rel", ["specs/requirements/rag-chatbot.md", ".claude/sdlc-jira.json"])
def test_new_workflow_files_allowed_without_open_plan(tmp_path, rel):
    root = make_project(tmp_path)
    assert run_hook(GATE, write_call(root, rel), root)[0] == 0
