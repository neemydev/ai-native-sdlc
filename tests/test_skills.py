"""Skill files: frontmatter, size, and links to templates."""
import re

import pytest

from conftest import REPO

SKILLS = ["workflow", "setup", "new-spec", "plan", "log-progress", "status"]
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


@pytest.mark.parametrize("name,hint", [("new-spec", "<short idea>"), ("plan", "<spec folder>"),
                                       ("log-progress", "[note]")])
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
