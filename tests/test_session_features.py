"""0.3.0 session features: nudge to a fresh session, better compaction, "start here" pointers."""
import json

import pytest

from conftest import REPO, edit_call, make_project, multiedit_call, run_hook, write_call

DONE = "plan_done.py"
COMPACT = "compact_notes.py"
NOTE = "session_status.py"


def post(call):
    """A PreToolUse-style call turned into the PostToolUse input."""
    return {**call, "hook_event_name": "PostToolUse", "tool_response": {"success": True}}


def context_of(out):
    data = json.loads(out)
    hso = data["hookSpecificOutput"]
    assert hso["hookEventName"] == "PostToolUse"
    return hso["additionalContext"]


# --- 1. Plan-done nudge (PostToolUse) -------------------------------------------------

def test_plan_moved_to_tested_suggests_fresh_session(tmp_path):
    root = make_project(tmp_path, plans={"003-login": "Tested"})
    call = edit_call(root, "specs/003-login/plan.md", "**Status:** Built", "**Status:** Tested")
    code, out, err = run_hook(DONE, post(call), root)
    assert code == 0, err
    text = context_of(out)
    assert "specs/003-login/plan.md" in text
    assert "/sdlc:log-progress" in text
    assert "/clear" in text


@pytest.mark.parametrize("old,new", [
    ("**Status:** Approved", "**Status:** Built"),     # not finished yet
    ("## Risks\nnone", "## Risks\nslow tests"),        # status line not touched
])
def test_other_plan_edits_say_nothing(tmp_path, old, new):
    root = make_project(tmp_path, plans={"003-login": "Tested"})
    call = edit_call(root, "specs/003-login/plan.md", old, new)
    assert run_hook(DONE, post(call), root) == (0, "", "")


def test_write_of_tested_plan_suggests_fresh_session(tmp_path):
    root = make_project(tmp_path, plans={"003-login": "Tested"})
    call = write_call(root, "specs/003-login/plan.md", "# Plan\n\n**Status:** Tested\n")
    assert "/clear" in context_of(run_hook(DONE, post(call), root)[1])


def test_multiedit_to_tested_suggests_fresh_session(tmp_path):
    root = make_project(tmp_path, plans={"003-login": "Tested"})
    call = multiedit_call(root, "specs/003-login/plan.md",
                          [("- Test output (real, pasted):", "- Test output: 5 passed"),
                           ("**Status:** Built", "**Status:** Tested")])
    assert "/clear" in context_of(run_hook(DONE, post(call), root)[1])


def test_upper_case_plan_name_counts(tmp_path):
    root = make_project(tmp_path, plans={"003-login": "Tested"})
    call = edit_call(root, "specs/003-login/PLAN.md", "**Status:** Built", "**Status:** Tested")
    assert "/clear" in context_of(run_hook(DONE, post(call), root)[1])


@pytest.mark.parametrize("rel", ["src/plan.md", "docs/plan.md", "specs/003-login/spec.md"])
def test_files_that_are_not_plans_say_nothing(tmp_path, rel):
    root = make_project(tmp_path)
    call = edit_call(root, rel, "**Status:** Built", "**Status:** Tested")
    assert run_hook(DONE, post(call), root) == (0, "", "")


def test_no_config_says_nothing(tmp_path):
    root = make_project(tmp_path, config=False, plans={"003-login": "Tested"})
    call = edit_call(root, "specs/003-login/plan.md", "**Status:** Built", "**Status:** Tested")
    assert run_hook(DONE, post(call), root) == (0, "", "")


def test_plan_done_bad_stdin_is_quiet(tmp_path):
    root = make_project(tmp_path)
    assert run_hook(DONE, "not json", root) == (0, "", "")


# --- 2. Better compaction (PreCompact) -------------------------------------------------

@pytest.mark.parametrize("trigger", ["manual", "auto"])
def test_compact_notes_tell_the_summary_what_to_keep(tmp_path, trigger):
    root = make_project(tmp_path, plans={"002-b": "Built"})
    payload = {"hook_event_name": "PreCompact", "trigger": trigger, "custom_instructions": None}
    code, out, err = run_hook(COMPACT, payload, root)
    assert code == 0, err          # never blocks compaction
    assert "specs/002-b/plan.md" in out
    assert "test" in out.lower()
    assert "decision" in out.lower()
    assert len(out) < 10_000       # the documented limit for summary instructions


def test_compact_notes_without_open_plan(tmp_path):
    root = make_project(tmp_path, plans={"001-a": "Tested"})
    code, out, _ = run_hook(COMPACT, {"hook_event_name": "PreCompact", "trigger": "auto"}, root)
    assert code == 0
    assert "sdlc" in out
    assert "001-a" not in out


def test_compact_notes_no_config_is_quiet(tmp_path):
    root = make_project(tmp_path, config=False)
    assert run_hook(COMPACT, {"hook_event_name": "PreCompact", "trigger": "manual"}, root) == (0, "", "")


def test_compact_notes_bad_stdin_never_blocks(tmp_path):
    root = make_project(tmp_path)
    code, _, _ = run_hook(COMPACT, "not json", root)
    assert code == 0


# --- 3. Session note: after a compact, and "start here" --------------------------------

def test_note_after_compact_warns_and_suggests_fresh_session(tmp_path):
    root = make_project(tmp_path, plans={"002-b": "Built"})
    _, out, _ = run_hook(NOTE, {"hook_event_name": "SessionStart", "source": "compact"}, root)
    assert "compacted" in out
    assert "/clear" in out


@pytest.mark.parametrize("source", ["startup", "clear", "resume"])
def test_note_without_compact_has_no_warning(tmp_path, source):
    root = make_project(tmp_path, plans={"002-b": "Built"})
    _, out, _ = run_hook(NOTE, {"hook_event_name": "SessionStart", "source": source}, root)
    assert "compacted" not in out


def test_note_points_at_open_plan_file(tmp_path):
    root = make_project(tmp_path, plans={"002-b": "Built"})
    _, out, _ = run_hook(NOTE, {"hook_event_name": "SessionStart", "source": "clear"}, root)
    assert "specs/002-b/plan.md" in out


def test_note_after_compact_is_still_short(tmp_path):
    root = make_project(tmp_path, plans={f"{i:03d}-x": "Built" for i in range(10)})
    _, out, _ = run_hook(NOTE, {"hook_event_name": "SessionStart", "source": "compact"}, root)
    assert len(out.splitlines()) <= 15


# --- 4-6. Skill, template and rule text --------------------------------------------------

def test_log_progress_ends_with_fresh_session_tip():
    text = (REPO / "skills/log-progress/SKILL.md").read_text()
    assert "/clear" in text


def test_plan_template_has_read_first_section():
    assert "## Read first" in (REPO / "templates/plan.md").read_text()


def test_plan_skill_fills_read_first():
    assert "Read first" in (REPO / "skills/plan/SKILL.md").read_text()


def test_rules_say_one_piece_of_work_per_session():
    text = (REPO / "skills/workflow/rules.md").read_text()
    assert "One piece of work per session" in text
    assert "/clear" in text


def test_readme_explains_fresh_sessions():
    text = (REPO / "README.md").read_text()
    assert "/clear" in text
    assert "/compact" in text
