"""Every plugin manifest must start the same server as the web page, and lead to files that exist."""
import asyncio
import json
import struct
import tomllib
from pathlib import Path

import pytest

import server

ROOT = Path(__file__).parent
START = {"command": "uvx", "args": ["--from", "git+https://github.com/Divyam-2308/YouMeant", "youmeant"]}
MANIFESTS = ["plugin.json", ".claude-plugin/plugin.json", ".antigravity-plugin/plugin.json"]


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


@pytest.mark.parametrize("path, extra", [("mcp.json", {"type": "stdio"}), ("mcp_config.json", {})])
def test_mcp_files_start_the_same_server(path, extra):
    assert read(path)["mcpServers"] == {"youmeant": {**START, **extra}}


@pytest.mark.parametrize("path", MANIFESTS)
def test_name_and_version(path):
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    assert (read(path)["name"], read(path)["version"]) == ("youmeant", project["version"])


def test_manifests_lead_to_files():
    listing = read("plugin.json")["extensions"]["com.openai"]["interface"]
    icons = [listing["logo"], listing["composerIcon"], read(".antigravity-plugin/plugin.json")["logo"]]
    assert {(ROOT / i).resolve() for i in icons} == {(ROOT / "assets" / "icon.png").resolve()}
    assert (ROOT / read(".claude-plugin/plugin.json")["mcpServers"]).samefile(ROOT / "mcp.json")
    [plugin] = read(".claude-plugin/marketplace.json")["plugins"]
    assert plugin["name"] == "youmeant" and (ROOT / plugin["source"]).samefile(ROOT)


def test_icon_is_a_large_square_png():
    data = (ROOT / "assets" / "icon.png").read_bytes()
    width, height = struct.unpack(">II", data[16:24])
    assert data.startswith(b"\x89PNG\r\n\x1a\n") and width == height >= 512


def test_openai_text_limits():
    listing = read("plugin.json")["extensions"]["com.openai"]["interface"]
    assert len(listing["displayName"]) <= 30 and len(listing["shortDescription"]) <= 30
    assert len(listing["defaultPrompt"]) <= 3


def test_tool_titles_and_hints():
    tools = {t.name: (t.title, t.annotations.read_only_hint, t.annotations.destructive_hint,
                      t.annotations.idempotent_hint, t.annotations.open_world_hint)
             for t in asyncio.run(server.mcp.list_tools())}
    assert tools == {
        "check_request": ("Check the request", True, False, True, False),
        "get_words": ("Get earlier words", True, False, True, False),
        "ask_meaning": ("Ask what you mean", False, True, False, False),
        "my_words": ("List my words", True, False, True, False)}
