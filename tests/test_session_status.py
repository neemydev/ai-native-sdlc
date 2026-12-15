"""session_status.py: the short note Claude sees at the start of a session."""
import json

from conftest import make_project, run_hook

NOTE = "session_status.py"
START = {"hook_event_name": "SessionStart", "source": "startup"}


def write_log(root, next_lines):
    (root / "progress").mkdir(exist_ok=True)
    bullets = "\n".join(f"- {line}" for line in next_lines)
    (root / "progress" / "log.md").write_text(
        f"# Progress Log\n\n---\n\n## 2026-12-13 — x\n\n**Done**\n- y\n\n**Next**\n{bullets}\n")


def test_no_config_prints_nothing(tmp_path):
    root = make_project(tmp_path, config=False)
    assert run_hook(NOTE, START, root) == (0, "", "")


def test_note_lists_code_paths_and_open_plan(tmp_path):
    root = make_project(tmp_path, code_paths=["src", "tests"],
                        plans={"001-a": "Tested", "002-b": "Built"})
    code, out, _ = run_hook(NOTE, START, root)
    assert code == 0
    assert "sdlc workflow" in out
    assert "src, tests" in out
    assert "Open plan: 002-b (built)" in out
    assert "001-a" not in out
    assert "current docs, not memory" in out
    assert "sdlc:workflow" in out and "/sdlc:status" in out


def test_note_without_open_plan(tmp_path):
    root = make_project(tmp_path, plans={"001-a": "Draft"})
    _, out, _ = run_hook(NOTE, START, root)
    assert "Open plan: none." in out


def test_note_includes_last_next_lines(tmp_path):
    root = make_project(tmp_path)
    write_log(root, ["try tools"])
    _, out, _ = run_hook(NOTE, START, root)
    assert 'Last progress "Next":' in out
    assert "- try tools" in out


def test_note_without_log_has_no_next_section(tmp_path):
    root = make_project(tmp_path)
    _, out, _ = run_hook(NOTE, START, root)
    assert "Next" not in out


def test_note_with_no_specs_or_progress(tmp_path):
    root = make_project(tmp_path)
    code, out, _ = run_hook(NOTE, START, root)
    assert code == 0
    assert "Open plan: none." in out


def test_note_mentions_env_guard_when_on(tmp_path):
    root = make_project(tmp_path)
    _, out, _ = run_hook(NOTE, START, root)
    assert ".env" in out


def test_note_skips_env_guard_when_off(tmp_path):
    root = make_project(tmp_path)
    (root / ".claude" / "sdlc.json").write_text(
        json.dumps({"version": 1, "code_paths": ["src"], "protect_env": False}))
    _, out, _ = run_hook(NOTE, START, root)
    assert "sdlc workflow" in out
    assert ".env" not in out


def test_note_is_short(tmp_path):
    root = make_project(tmp_path, plans={f"{i:03d}-p": "Built" for i in range(1, 11)})
    write_log(root, ["a", "b", "c", "d", "e"])
    _, out, _ = run_hook(NOTE, START, root)
    assert len(out.splitlines()) <= 15
    assert "and 7 more" in out


def test_broken_stdin_still_prints_note(tmp_path):
    root = make_project(tmp_path)
    code, out, _ = run_hook(NOTE, "", root)
    assert code == 0
    assert "sdlc workflow" in out


def test_note_names_requirements_documents(tmp_path):
    root = make_project(tmp_path)
    req = root / "specs" / "requirements"
    req.mkdir(parents=True)
    (req / "rag-chatbot.md").write_text("# Requirements")
    _, out, _ = run_hook(NOTE, START, root)
    assert "Requirements: specs/requirements/rag-chatbot.md (see Build order)." in out


def test_note_without_requirements_has_no_line(tmp_path):
    root = make_project(tmp_path)
    _, out, _ = run_hook(NOTE, START, root)
    assert "Requirements:" not in out
