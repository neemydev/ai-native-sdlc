"""spec_gate.py rule 2: plan status moves in order, and only a human approves."""
import pytest

from conftest import edit_call, make_project, multiedit_call, run_hook, write_call

GATE = "spec_gate.py"
PLAN = "specs/001-x/plan.md"
HUMAN_MSG = ("Blocked by sdlc: only a human can approve a plan. "
             "Ask the user to change the Status line to Approved.")


def status_edit(root, before, after, **kw):
    return edit_call(root, PLAN, f"**Status:** {before}", f"**Status:** {after}", **kw)


def test_new_plan_as_draft_allowed(tmp_path):
    root = make_project(tmp_path)
    code, _, _ = run_hook(GATE, write_call(root, PLAN, "# Plan\n\n**Status:** Draft\n"), root)
    assert code == 0


@pytest.mark.parametrize("status", ["Approved", "Built", "Tested"])
def test_new_plan_not_draft_blocked(tmp_path, status):
    root = make_project(tmp_path)
    code, _, err = run_hook(GATE, write_call(root, PLAN, f"**Status:** {status}\n"), root)
    assert code == 2
    assert err.startswith("Blocked by sdlc:")


def test_new_plan_approved_gets_human_message(tmp_path):
    root = make_project(tmp_path)
    _, _, err = run_hook(GATE, write_call(root, PLAN, "**Status:** Approved\n"), root)
    assert err.strip() == HUMAN_MSG


def test_new_plan_without_status_blocked(tmp_path):
    root = make_project(tmp_path)
    code, _, err = run_hook(GATE, write_call(root, PLAN, "# Plan\n\nno status\n"), root)
    assert code == 2
    assert "from new file to no status" in err
    assert "Allowed next step: Draft" in err


def test_draft_to_approved_blocked_with_human_message(tmp_path):
    root = make_project(tmp_path, plans={"001-x": "Draft"})
    code, _, err = run_hook(GATE, status_edit(root, "Draft", "Approved"), root)
    assert code == 2
    assert err.strip() == HUMAN_MSG


def test_draft_to_built_blocked(tmp_path):
    root = make_project(tmp_path, plans={"001-x": "Draft"})
    code, _, err = run_hook(GATE, status_edit(root, "Draft", "Built"), root)
    assert code == 2
    assert "plan status can't go from draft to built" in err
    assert "Allowed next step: Approved (by the user)" in err


@pytest.mark.parametrize("before,after", [("Approved", "Built"), ("Built", "Tested")])
def test_allowed_moves(tmp_path, before, after):
    root = make_project(tmp_path, plans={"001-x": before})
    assert run_hook(GATE, status_edit(root, before, after), root)[0] == 0


@pytest.mark.parametrize("before,after", [("Tested", "Built"), ("Built", "Approved"),
                                          ("Approved", "Tested"), ("Tested", "Draft")])
def test_backward_or_skipping_moves_blocked(tmp_path, before, after):
    root = make_project(tmp_path, plans={"001-x": before})
    assert run_hook(GATE, status_edit(root, before, after), root)[0] == 2


def test_tested_message_says_start_new_plan(tmp_path):
    root = make_project(tmp_path, plans={"001-x": "Tested"})
    _, _, err = run_hook(GATE, status_edit(root, "Tested", "Built"), root)
    assert "Allowed next step: none (start a new plan)" in err


def test_removing_status_line_blocked(tmp_path):
    root = make_project(tmp_path, plans={"001-x": "Built"})
    payload = edit_call(root, PLAN, "**Status:** Built\n", "")
    code, _, err = run_hook(GATE, payload, root)
    assert code == 2
    assert "from built to no status" in err


def test_approved_plan_body_editable(tmp_path):
    root = make_project(tmp_path, plans={"001-x": "Approved"})
    payload = edit_call(root, PLAN, "## Risks\nnone", "## Risks\nthe API may be slow")
    assert run_hook(GATE, payload, root)[0] == 0


def test_write_over_existing_plan_checked(tmp_path):
    root = make_project(tmp_path, plans={"001-x": "Draft"})
    payload = write_call(root, PLAN, "# Plan\n\nStatus: Built\n")
    assert run_hook(GATE, payload, root)[0] == 2


def test_multiedit_applied_in_order_allowed(tmp_path):
    root = make_project(tmp_path, plans={"001-x": "Approved"})
    payload = multiedit_call(root, PLAN, [("## Risks\nnone", "## Risks\nsome"),
                                          ("**Status:** Approved", "**Status:** Built")])
    assert run_hook(GATE, payload, root)[0] == 0


def test_multiedit_ending_in_approved_blocked(tmp_path):
    root = make_project(tmp_path, plans={"001-x": "Draft"})
    payload = multiedit_call(root, PLAN, [("**Status:** Draft", "**Status:** Built"),
                                          ("**Status:** Built", "**Status:** Approved")])
    code, _, err = run_hook(GATE, payload, root)
    assert code == 2
    assert err.strip() == HUMAN_MSG


def test_replace_all_used(tmp_path):
    root = make_project(tmp_path, plans={"001-x": "Draft"})
    payload = edit_call(root, PLAN, "Draft", "Approved", replace_all=True)
    assert run_hook(GATE, payload, root)[0] == 2


def test_old_string_not_found_blocked(tmp_path):
    # Edit matches curly and straight quotes as equal, so "not found" is not safe to allow.
    root = make_project(tmp_path, plans={"001-x": "Draft"})
    payload = edit_call(root, PLAN, "text that is not there", "**Status:** Approved")
    code, _, err = run_hook(GATE, payload, root)
    assert code == 2
    assert "could not check this plan edit" in err


def test_loose_spelling_still_caught(tmp_path):
    root = make_project(tmp_path)
    plan = root / PLAN
    plan.parent.mkdir(parents=True)
    plan.write_text("# Plan\nStatus: draft\n")
    payload = edit_call(root, PLAN, "Status: draft", "Status: APPROVED")
    assert run_hook(GATE, payload, root)[0] == 2


def test_dotdot_path_to_plan_checked(tmp_path):
    root = make_project(tmp_path, plans={"001-x": "Draft"})
    payload = status_edit(root, "Draft", "Approved")
    payload["tool_input"]["file_path"] = str(root / "src" / ".." / PLAN)
    assert run_hook(GATE, payload, root)[0] == 2


def test_grouped_plan_checked(tmp_path):
    root = make_project(tmp_path, plans={"web/001-x": "Draft"})
    payload = edit_call(root, "specs/web/001-x/plan.md", "**Status:** Draft", "**Status:** Approved")
    assert run_hook(GATE, payload, root)[0] == 2


def test_spec_md_status_not_restricted(tmp_path):
    root = make_project(tmp_path)
    spec = root / "specs" / "001-x" / "spec.md"
    spec.parent.mkdir(parents=True)
    spec.write_text("**Status:** Draft\n")
    payload = edit_call(root, "specs/001-x/spec.md", "**Status:** Draft", "**Status:** Approved")
    assert run_hook(GATE, payload, root)[0] == 0


def test_plan_name_in_other_case_checked(tmp_path):
    # macOS and Windows ignore case, so PLAN.md overwrites plan.md.
    root = make_project(tmp_path, plans={"001-x": "Draft"})
    payload = write_call(root, "specs/001-x/PLAN.md", "**Status:** Approved\n")
    assert run_hook(GATE, payload, root)[0] == 2
