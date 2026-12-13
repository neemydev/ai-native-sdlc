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


def test_gate_matcher_covers_file_tools():
    pre = [g for e, g, _ in all_commands() if e == "PreToolUse"]
    assert len(pre) == 1
    assert pre[0]["matcher"] == "Edit|Write|MultiEdit|NotebookEdit"
    assert "spec_gate.py" in pre[0]["hooks"][0]["command"]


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
    for event, _, hook in all_commands():
        cmd = hook["command"].replace("${CLAUDE_PLUGIN_ROOT}", str(plugin))
        proc = subprocess.run(cmd, shell=True, input=payload, capture_output=True, text=True,
                              env={"PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin",
                                   "CLAUDE_PROJECT_DIR": str(project)}, timeout=20)
        results[event] = proc
    # The gate really ran: it blocked code with no plan (exit 2), not "file not found".
    assert results["PreToolUse"].returncode == 2, results["PreToolUse"].stderr
    assert "Blocked by sdlc" in results["PreToolUse"].stderr
    assert results["SessionStart"].returncode == 0
    assert "sdlc workflow" in results["SessionStart"].stdout
