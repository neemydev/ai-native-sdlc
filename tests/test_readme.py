"""README, CHANGELOG and CI files."""
import json

from conftest import REPO


def readme():
    return (REPO / "README.md").read_text()


def test_readme_has_install_commands():
    assert "/plugin marketplace add neemydev/ai-native-sdlc" in readme()
    assert "/plugin install sdlc@neemydev" in readme()


def test_readme_says_not_official():
    assert "Not an official Anthropic product." in readme()


def test_readme_explains_turning_off_and_updating():
    text = readme()
    assert "delete `.claude/sdlc.json`" in text
    assert "/plugin marketplace update neemydev" in text
    assert "/plugin update sdlc@neemydev" in text


def test_readme_states_known_limit():
    assert "shell commands" in readme()


def test_readme_badge_matches_version():
    version = json.loads((REPO / ".claude-plugin/plugin.json").read_text())["version"]
    assert f"version-{version}-" in readme()


def test_readme_explains_env_guard():
    text = readme()
    assert ".env.example" in text
    assert '"protect_env": false' in text


def test_changelog_matches_version():
    version = json.loads((REPO / ".claude-plugin/plugin.json").read_text())["version"]
    assert f"## {version}" in (REPO / "CHANGELOG.md").read_text()


def test_ci_runs_pytest():
    ci = (REPO / ".github/workflows/test.yml").read_text()
    assert "uv run pytest" in ci
    assert "pull_request" in ci


def test_no_private_details_in_repo():
    # The repo is public: no personal email, SSH alias or local temp paths.
    skip = {".venv", ".git", ".pytest_cache", "__pycache__", ".superpowers"}
    for path in REPO.rglob("*"):
        if path.is_dir() or skip & set(path.parts) or path.name == "test_readme.py":
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for word in ["@gmail.com", "github-personal", "/private/tmp", "naeemyousaf"]:
            assert word not in text, f"{word} in {path.relative_to(REPO)}"


def test_readme_covers_new_commands():
    text = readme()
    for phrase in ["/sdlc:discover", "/sdlc:new-spec step", "/sdlc:jira", "read only"]:
        assert phrase in text, phrase
