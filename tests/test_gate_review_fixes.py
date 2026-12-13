"""Gate holes found in the final review. Each test is a real bypass that must stay closed."""
import os
from pathlib import Path

import pytest

from conftest import edit_call, make_project, run_hook, write_call

GATE = "spec_gate.py"
NOTE = "session_status.py"


# ---------- C1: a plan right inside specs/ ----------

def test_plan_at_specs_root_checked(tmp_path):
    root = make_project(tmp_path)
    payload = write_call(root, "specs/plan.md", "# Plan\n\n**Status:** Approved\n")
    assert run_hook(GATE, payload, root)[0] == 2


# ---------- C2: Edit that creates a file, or matches loosely ----------

def test_edit_creating_new_plan_as_approved_blocked(tmp_path):
    root = make_project(tmp_path)
    payload = edit_call(root, "specs/002-y/plan.md", "", "**Status:** Approved\n")
    assert run_hook(GATE, payload, root)[0] == 2


def test_edit_creating_new_plan_as_draft_allowed(tmp_path):
    root = make_project(tmp_path)
    payload = edit_call(root, "specs/002-y/plan.md", "", "# Plan\n\n**Status:** Draft\n")
    assert run_hook(GATE, payload, root)[0] == 0


def test_edit_with_empty_old_string_on_existing_plan_blocked(tmp_path):
    root = make_project(tmp_path, plans={"001-x": "Draft"})
    payload = edit_call(root, "specs/001-x/plan.md", "", "**Status:** Approved\n")
    assert run_hook(GATE, payload, root)[0] == 2


def test_curly_quote_trick_blocked(tmp_path):
    root = make_project(tmp_path)
    plan = root / "specs" / "001-x" / "plan.md"
    plan.parent.mkdir(parents=True)
    plan.write_text("# Plan\n\n**Status:** Draft ‘q’\n")
    payload = edit_call(root, "specs/001-x/plan.md", "**Status:** Draft 'q'", "**Status:** Approved 'q'")
    assert run_hook(GATE, payload, root)[0] == 2


# ---------- C3: other names for the same file ----------

def test_long_s_code_path_gated(tmp_path):
    root = make_project(tmp_path)
    assert run_hook(GATE, write_call(root, "ſrc/app.py"), root)[0] == 2


def test_long_s_plan_checked(tmp_path):
    root = make_project(tmp_path)
    payload = write_call(root, "ſpecs/001-x/plan.md", "**Status:** Approved\n")
    assert run_hook(GATE, payload, root)[0] == 2


def test_long_s_config_blocked(tmp_path):
    root = make_project(tmp_path)
    payload = write_call(root, ".claude/ſdlc.json", '{"version": 1, "code_paths": []}')
    assert run_hook(GATE, payload, root)[0] == 2


FIRMLINK = Path("/System/Volumes/Data")


@pytest.mark.skipif(not FIRMLINK.is_dir(), reason="macOS only")
def test_second_name_for_project_folder_gated(tmp_path):
    root = make_project(tmp_path)
    (root / "src").mkdir()
    other = FIRMLINK / str(root.resolve()).lstrip("/") / "src" / "app.py"
    if not os.path.exists(other.parent) or not os.path.samefile(other.parent, root / "src"):
        pytest.skip("no firmlink for this temp folder")
    payload = write_call(root, str(other))
    assert run_hook(GATE, payload, root)[0] == 2


# ---------- I1: Claude Code settings can switch the plugin off ----------

@pytest.mark.parametrize("name", ["settings.json", "settings.local.json"])
def test_claude_settings_blocked(tmp_path, name):
    root = make_project(tmp_path, plans={"001-x": "Built"})
    payload = write_call(root, f".claude/{name}", '{"disableAllHooks": true}')
    code, _, err = run_hook(GATE, payload, root)
    assert code == 2
    assert "only a human edits Claude Code settings" in err


def test_other_claude_files_allowed(tmp_path):
    root = make_project(tmp_path)
    assert run_hook(GATE, write_call(root, ".claude/rules/sdlc.md", "x"), root)[0] == 0


# ---------- I2: git worktrees under .claude/worktrees/ ----------

WT = ".claude/worktrees/w1"


def test_worktree_code_gated(tmp_path):
    root = make_project(tmp_path)
    assert run_hook(GATE, write_call(root, f"{WT}/src/app.py"), root)[0] == 2


def test_worktree_code_allowed_with_open_plan_in_main(tmp_path):
    root = make_project(tmp_path, plans={"001-x": "Approved"})
    assert run_hook(GATE, write_call(root, f"{WT}/src/app.py"), root)[0] == 0


def test_worktree_code_allowed_with_open_plan_in_worktree(tmp_path):
    root = make_project(tmp_path)
    plan = root / WT / "specs" / "001-x" / "plan.md"
    plan.parent.mkdir(parents=True)
    plan.write_text("**Status:** Built\n")
    assert run_hook(GATE, write_call(root, f"{WT}/src/app.py"), root)[0] == 0


def test_worktree_plan_approval_blocked(tmp_path):
    root = make_project(tmp_path)
    payload = write_call(root, f"{WT}/specs/001-x/plan.md", "**Status:** Approved\n")
    assert run_hook(GATE, payload, root)[0] == 2


def test_worktree_config_blocked(tmp_path):
    root = make_project(tmp_path)
    cfg = root / WT / ".claude" / "sdlc.json"
    cfg.parent.mkdir(parents=True)
    cfg.write_text('{"version": 1, "code_paths": ["src"]}')
    payload = write_call(root, f"{WT}/.claude/sdlc.json", '{"version": 1, "code_paths": []}')
    assert run_hook(GATE, payload, root)[0] == 2


# ---------- I3: a crash must not open the gate ----------

def test_badly_encoded_plan_does_not_open_gate(tmp_path):
    root = make_project(tmp_path)
    plan = root / "specs" / "001-x" / "plan.md"
    plan.parent.mkdir(parents=True)
    plan.write_bytes("**Status:** Draft café\n".encode("latin-1"))
    code, _, err = run_hook(GATE, write_call(root, "src/app.py"), root)
    assert code == 2
    assert err.startswith("Blocked by sdlc:")


def test_badly_encoded_log_keeps_session_note(tmp_path):
    root = make_project(tmp_path)
    (root / "progress").mkdir()
    (root / "progress" / "log.md").write_bytes("**Next**\n- café\n".encode("latin-1"))
    code, out, _ = run_hook(NOTE, {}, root)
    assert code == 0
    assert "sdlc workflow" in out


# ---------- I4: the gate's own files ----------

def test_plugin_files_blocked(tmp_path):
    root = make_project(tmp_path)
    plugin = tmp_path / "plugin"
    (plugin / "scripts").mkdir(parents=True)
    payload = write_call(root, str(plugin / "scripts" / "sdlc_common.py"), "x")
    code, _, err = run_hook(GATE, payload, root, {"CLAUDE_PLUGIN_ROOT": str(plugin)})
    assert code == 2
    assert "plugin's own files" in err


def test_plugin_inside_project_follows_normal_rules(tmp_path):
    # Working on the plugin's own repo: the project rules apply, not a blanket block.
    root = make_project(tmp_path)
    payload = write_call(root, "README.md", "x")
    assert run_hook(GATE, payload, root, {"CLAUDE_PLUGIN_ROOT": str(root)})[0] == 0
