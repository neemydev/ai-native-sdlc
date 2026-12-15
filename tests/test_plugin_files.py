"""The plugin and marketplace manifests."""
import json

from conftest import REPO


def test_plugin_manifest():
    data = json.loads((REPO / ".claude-plugin/plugin.json").read_text())
    assert data["name"] == "sdlc"
    assert data["version"] == "0.4.0"
    assert data["license"] == "MIT"
    assert data["description"].strip()


def test_marketplace_points_at_repo_root():
    data = json.loads((REPO / ".claude-plugin/marketplace.json").read_text())
    assert data["name"] == "neemydev"
    assert data["owner"]["name"] == "neemydev"
    assert len(data["plugins"]) == 1
    entry = data["plugins"][0]
    assert entry["name"] == "sdlc"
    assert entry["source"] == "./"
    assert entry["description"].strip()
    assert "version" not in entry  # version lives only in plugin.json
