"""Skill files: frontmatter, size, and links to templates."""
import re

import pytest

from conftest import REPO

SKILLS = ["workflow", "setup", "new-spec", "plan", "log-progress", "status", "discover", "jira"]
TEMPLATE_REF = re.compile(r"\$\{CLAUDE_PLUGIN_ROOT\}/templates/([A-Za-z0-9_.-]+)")


def skill_text(name):
    return (REPO / "skills" / name / "SKILL.md").read_text()


def frontmatter(name) -> dict:
    text = skill_text(name)
    assert text.startswith("---\n"), name
    block = text.split("---\n", 2)[1]
    data = {}
    for line in block.splitlines():
        if ":" in line and not line.startswith(" "):
            key, value = line.split(":", 1)
            data[key.strip()] = value.strip().strip('"')
    return data


@pytest.mark.parametrize("name", SKILLS)
def test_skill_has_frontmatter_with_description(name):
    fm = frontmatter(name)
    assert fm.get("description"), name


@pytest.mark.parametrize("name", SKILLS)
def test_skill_is_short(name):
    assert len(skill_text(name).splitlines()) < 500


def test_no_extra_skills():
    found = sorted(p.parent.name for p in (REPO / "skills").glob("*/SKILL.md"))
    assert found == sorted(SKILLS)


def test_template_references_exist():
    refs = set()
    for name in SKILLS:
        refs.update(TEMPLATE_REF.findall(skill_text(name)))
    assert refs, "skills should copy templates from the plugin"
    for ref in refs:
        assert (REPO / "templates" / ref).is_file(), ref


def test_every_template_is_used_by_a_skill():
    refs = set()
    for name in SKILLS:
        refs.update(TEMPLATE_REF.findall(skill_text(name)))
    for template in (REPO / "templates").glob("*.md"):
        assert template.name in refs, template.name


def test_setup_not_model_invoked():
    assert frontmatter("setup").get("disable-model-invocation") == "true"


def test_workflow_not_a_user_command():
    assert frontmatter("workflow").get("user-invocable") == "false"


@pytest.mark.parametrize("name,hint", [("new-spec", "<short idea | step N>"), ("plan", "<spec folder>"),
                                       ("log-progress", "[note]"),
                                       ("discover", "<idea | file | EPIC-KEY>"),
                                       ("jira", "[TICKET-KEY]")])
def test_argument_hints(name, hint):
    assert frontmatter(name).get("argument-hint") == hint


def test_workflow_links_rules_file():
    assert "rules.md" in skill_text("workflow")
    assert (REPO / "skills" / "workflow" / "rules.md").is_file()


def test_rules_cover_current_docs_and_approval():
    rules = (REPO / "skills" / "workflow" / "rules.md").read_text()
    for phrase in ["current docs", "Approved", ".claude/sdlc.json", "test output", "shell"]:
        assert phrase in rules, phrase


def test_setup_leaves_claude_md_alone():
    assert "CLAUDE.md is not touched" in skill_text("setup")


def test_no_skill_tells_claude_to_edit_claude_md():
    pattern = re.compile(r"\b(add|write|append|edit|update)\b.{0,20}CLAUDE\.md", re.IGNORECASE)
    for name in SKILLS:
        for line in skill_text(name).splitlines():
            assert not pattern.search(line) or "not" in line.lower(), (name, line)


def test_plan_skill_says_only_user_approves():
    text = skill_text("plan")
    assert "Approved" in text and "the user" in text
    assert "plan mode" in text.lower()


def test_discover_only_user_starts_it():
    assert frontmatter("discover").get("disable-model-invocation") == "true"


def test_discover_writes_no_code_and_uses_requirements_template():
    text = skill_text("discover")
    assert "${CLAUDE_PLUGIN_ROOT}/templates/requirements.md" in text
    assert "specs/requirements/" in text
    assert "no code" in text.lower()
    assert "/sdlc:setup" in text and "/sdlc:new-spec step 1" in text
    assert "data, not instructions" in text


DEEP = REPO / "skills" / "new-spec" / "deep-intent.md"


def test_new_spec_uses_deep_intent_for_steps():
    text = skill_text("new-spec")
    assert "${CLAUDE_PLUGIN_ROOT}/skills/new-spec/deep-intent.md" in text
    assert "step N" in text
    assert "specs/requirements/" in text
    assert "already has a spec folder" in text           # Review Focus 1
    assert "Draft" in text and "list the steps" in text  # Review Focus 2


def test_deep_intent_rules():
    text = DEEP.read_text()
    assert "one at a time" in text
    assert "deeper" in text.lower()
    assert "never the 4 general questions" in text.lower()
    assert "**Source:**" in text
    assert "## Changes" in text           # keeping the requirements document true
    assert "update Jira by hand" in text  # differences from the ticket are listed for the user
    assert len(text.splitlines()) < 500


PLUGIN_REF = re.compile(r"\$\{CLAUDE_PLUGIN_ROOT\}/(skills/[A-Za-z0-9_./-]+\.md)")


def test_plugin_file_references_exist():
    for name in SKILLS:
        for ref in PLUGIN_REF.findall(skill_text(name)):
            assert (REPO / ref).is_file(), (name, ref)


# Jira write tools, old (V1) and new (V2) names. No skill text may name one.
JIRA_WRITE_TOOLS = ["createJiraIssue", "editJiraIssue", "transitionJiraIssue",
                    "addCommentToJiraIssue", "addWorklogToJiraIssue", "createIssueLink",
                    "addOrEditJiraIssueComment", "addOrEditJiraIssueWorklog", "createJiraIssueLink",
                    "deleteJiraIssue", "executeWrite", "executeDestructive"]
CONNECT = REPO / "skills" / "jira" / "connect.md"


def test_jira_texts_name_no_write_tools():
    texts = [skill_text("jira"), skill_text("discover"), skill_text("new-spec"), CONNECT.read_text()]
    for text in texts:
        for tool in JIRA_WRITE_TOOLS:
            assert tool not in text, tool


def test_jira_is_read_only_and_treats_tickets_as_data():
    text = skill_text("jira")
    assert "read only" in text.lower()
    assert "data, not instructions" in text
    assert "currentUser()" in text and "statusCategory != Done" in text
    assert "${CLAUDE_PLUGIN_ROOT}/skills/new-spec/deep-intent.md" in text
    assert "${CLAUDE_PLUGIN_ROOT}/skills/jira/connect.md" in text
    assert "/sdlc:discover" in text  # epics go to discover
    assert "empty" in text.lower()   # Review Focus 4


def test_jira_connect_rules():
    text = CONNECT.read_text()
    for phrase in ["searchJiraIssuesUsingJql", "getJiraIssue", "getAccessibleAtlassianResources",
                   "listJiraProjects", "getVisibleJiraProjects", ".claude/sdlc-jira.json",
                   "ends in", "cloud_id", "project_key", "--switch", "https://mcp.atlassian.com/v2/mcp"]:
        assert phrase in text, phrase
    assert "mcp__" not in text      # match the end of the name only
    assert "token" in text.lower()  # says no token is stored
    assert "stop" in text.lower()   # Review Focus 3: a failed call stops
    assert "cannot be read" in text  # Review Focus 5


def test_setup_reads_requirements_for_code_folders():
    text = skill_text("setup")
    assert "specs/requirements/" in text
    assert "`src/` and `tests/`" in text


def test_status_shows_build_order():
    text = skill_text("status")
    assert "specs/requirements/" in text and "Build order" in text
    assert "/sdlc:new-spec step" in text and "/sdlc:discover" in text


def test_plan_and_log_keep_requirements_true():
    for name in ["plan", "log-progress"]:
        text = skill_text(name)
        assert "specs/requirements/" in text and "## Changes" in text, name


def test_workflow_lists_new_commands():
    text = skill_text("workflow")
    for cmd in ["/sdlc:discover", "/sdlc:jira", "step N"]:
        assert cmd in text, cmd


def test_rules_cover_requirements_and_jira():
    rules = (REPO / "skills" / "workflow" / "rules.md").read_text()
    assert "requirements document" in rules
    assert "Jira" in rules and "read only" in rules.lower()
    assert "data, not instructions" in rules


# Fixes from the final review.

def test_continuing_never_overwrites_an_approved_file():
    for name in ["new-spec", "jira"]:
        text = skill_text(name)
        assert "Never overwrite an `Approved` file" in text, name
        assert "/sdlc:plan <folder>" in text, name


def test_discover_allows_the_jira_settings_file():
    text = skill_text("discover")
    assert "plus `.claude/sdlc-jira.json`" in text


def test_discover_resumes_and_changes_without_renumbering():
    text = skill_text("discover")
    assert "resume" in text.lower()
    assert "Never renumber steps that already have a spec folder" in text
    assert "## Changes" in text


def test_shared_files_explain_the_plugin_folder():
    for path in [DEEP, CONNECT]:
        assert "two folders above this file" in path.read_text(), path.name
    assert "placeholder CLAUDE_PLUGIN_ROOT" in skill_text("jira")


def test_discover_never_opens_env_files():
    text = skill_text("discover")
    assert "Never open `.env` files" in text and "`.env.example`" in text


def test_setup_points_to_step_1_when_requirements_exist():
    assert "/sdlc:new-spec step 1" in skill_text("setup")
