"""hooks/hooks.json registers the two scripts correctly."""
import json
import re
import shutil
import subprocess

from conftest import REPO, make_project

HOOKS = REPO / "hooks" / "hooks.json"
SCRIPT_REF = re.compile(r"\$\{CLAUDE_PLUGIN_ROOT\}/scripts/([a-z_]+\.py)")


def all_commands():
    data = json.loads(HOOKS.read_text())
    for event, groups in data["hooks"].items():
        for group in groups:
            for hook in group["hooks"]:
                yield event, group, hook


def test_hooks_json_points_at_existing_scripts():
    commands = list(all_commands())
    assert commands
    for _, _, hook in commands:
        assert hook["type"] == "command"
        names = SCRIPT_REF.findall(hook["command"])
        assert len(names) == 1, hook["command"]
        assert (REPO / "scripts" / names[0]).is_file()


def pre_tool_groups():
    groups = [g for e, g, _ in all_commands() if e == "PreToolUse"]
    return {SCRIPT_REF.findall(g["hooks"][0]["command"])[0]: g for g in groups}


def test_gate_matcher_covers_file_tools():
    gate = pre_tool_groups()["spec_gate.py"]
    assert gate["matcher"] == "Edit|Write|MultiEdit|NotebookEdit"


def test_env_guard_matcher_covers_read_search_and_shell():
    guard = pre_tool_groups()["env_guard.py"]
    assert set(guard["matcher"].split("|")) == {
        "Read", "Edit", "Write", "MultiEdit", "NotebookEdit", "Grep", "Glob", "Bash"}


def test_post_tool_use_runs_plan_done_on_file_edits():
    post = [g for e, g, _ in all_commands() if e == "PostToolUse"]
    assert len(post) == 1
    assert set(post[0]["matcher"].split("|")) == {"Edit", "Write", "MultiEdit"}
    assert "plan_done.py" in post[0]["hooks"][0]["command"]


def test_pre_compact_runs_compact_notes_for_manual_and_auto():
    pre = [g for e, g, _ in all_commands() if e == "PreCompact"]
    assert len(pre) == 1
    assert "matcher" not in pre[0]  # no matcher = both /compact and auto-compact
    assert "compact_notes.py" in pre[0]["hooks"][0]["command"]


def test_session_start_runs_status_script():
    start = [h for e, _, h in all_commands() if e == "SessionStart"]
    assert len(start) == 1
    assert "session_status.py" in start[0]["command"]


def test_commands_work_from_path_with_space(tmp_path):
    plugin = tmp_path / "My Plugins" / "sdlc"
    shutil.copytree(REPO / "scripts", plugin / "scripts")
    project = make_project(tmp_path)  # has config, no plans
    payload = json.dumps({"tool_name": "Write", "cwd": str(project),
                          "tool_input": {"file_path": str(project / "src" / "a.py"), "content": "x"}})
    results = {}
    for _, _, hook in all_commands():
        cmd = hook["command"].replace("${CLAUDE_PLUGIN_ROOT}", str(plugin))
        proc = subprocess.run(cmd, shell=True, input=payload, capture_output=True, text=True,
                              env={"PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin",
                                   "CLAUDE_PROJECT_DIR": str(project)}, timeout=20)
        results[SCRIPT_REF.findall(hook["command"])[0]] = proc
    # The gate really ran: it blocked code with no plan (exit 2), not "file not found".
    assert results["spec_gate.py"].returncode == 2, results["spec_gate.py"].stderr
    assert "Blocked by sdlc" in results["spec_gate.py"].stderr
    # The .env guard really ran and let a normal file through.
    assert results["env_guard.py"].returncode == 0, results["env_guard.py"].stderr
    assert results["session_status.py"].returncode == 0
    assert "sdlc workflow" in results["session_status.py"].stdout
    # The new scripts ran too (a missing file would exit 2).
    assert results["plan_done.py"].returncode == 0, results["plan_done.py"].stderr
    assert results["compact_notes.py"].returncode == 0, results["compact_notes.py"].stderr
    assert "sdlc" in results["compact_notes.py"].stdout
