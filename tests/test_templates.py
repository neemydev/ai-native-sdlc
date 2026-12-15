"""Templates the skills copy into projects."""
import pytest

from conftest import REPO
from sdlc_common import read_status

T = REPO / "templates"
ALL = ["intent.md", "spec.md", "plan.md", "progress-log.md", "specs-README.md", "project-rules.md",
       "requirements.md"]


def text(name):
    return (T / name).read_text()


@pytest.mark.parametrize("name", ALL)
def test_template_exists_and_not_empty(name):
    assert text(name).strip()


@pytest.mark.parametrize("name", ["intent.md", "spec.md", "plan.md", "requirements.md"])
def test_template_starts_as_draft(name):
    assert read_status(text(name)) == "draft"


def test_intent_template_sections():
    for h in ["**Source:**", "## Problem", "## What I want", "## Who it affects", "## Limits",
              "## Open questions"]:
        assert h in text("intent.md"), h


def test_requirements_template_sections():
    t = text("requirements.md")
    for h in ["**Source:**", "## Features", "## Tools and services", "## Build order",
              "| Step | What | Covers | Jira | Spec folder |", "## Sources",
              "## Open questions", "## Changes"]:
        assert h in t, h


def test_spec_template_has_numbered_requirements_sources_and_concerns():
    t = text("spec.md")
    for h in ["## Requirements", "R1", "## Example", "## Design", "## How each limit is met",
              "## Out of scope", "## Sources", "## Concerns"]:
        assert h in t, h


def test_plan_template_sections():
    t = text("plan.md")
    for h in ["## Files that change", "## Order of work", "## Risks", "## Proof", "## After building"]:
        assert h in t, h


def test_progress_log_template_shape():
    t = text("progress-log.md")
    for h in ["**Done**", "**Learned**", "**Next**"]:
        assert h in t, h


def test_specs_readme_explains_status_and_human_approval():
    t = text("specs-README.md")
    for word in ["Draft", "Approved", "Built", "Tested", "only the user", "/sdlc:new-spec", "/sdlc:plan",
                 "specs/requirements/", "/sdlc:discover", "/sdlc:jira"]:
        assert word in t, word


def test_project_rules_headings():
    t = text("project-rules.md")
    for h in ["# Project rules (sdlc)", "## Docs", "## Tests", "## Code folders", "## Things Claude gets wrong"]:
        assert h in t, h


@pytest.mark.parametrize("name", ALL)
def test_no_project_specific_words(name):
    t = text(name).lower()
    for word in ["livekit", "dental", "agents/", "receptionist"]:
        assert word not in t, word
