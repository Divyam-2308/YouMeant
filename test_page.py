"""Every connect button, command and JSON block on the page must start the same server."""
import base64
import json
import tomllib
from html.parser import HTMLParser
from importlib.metadata import EntryPoint
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

import server

ROOT = Path(__file__).parent
ARGS = ["--from", "git+https://github.com/Divyam-2308/YouMeant", "youmeant"]


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links, self.blocks, self.inside = [], [], False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "data-server" in attrs:
            if tag == "a":
                self.links.append(attrs["href"])
            else:
                self.inside = True
                self.blocks.append("")

    def handle_endtag(self, tag):
        if tag == "pre":
            self.inside = False

    def handle_data(self, data):
        if self.inside:
            self.blocks[-1] += data


PAGE = Page()
PAGE.feed((ROOT / "docs" / "index.html").read_text(encoding="utf-8"))


def test_connect_buttons():
    cursor, vscode = PAGE.links
    query = parse_qs(urlsplit(cursor).query)
    assert query["name"] == ["youmeant"]
    assert json.loads(base64.b64decode(query["config"][0], validate=True)) == {"command": "uvx", "args": ARGS}
    assert json.loads(unquote(vscode.removeprefix("vscode:mcp/install?"))) == {"name": "youmeant", "command": "uvx", "args": ARGS}


def test_commands_and_json():
    commands = [b for b in PAGE.blocks if not b.startswith("{")]
    configs = [json.loads(b)["mcpServers"]["youmeant"] for b in PAGE.blocks if b.startswith("{")]
    assert [c.split()[0] for c in commands] == ["claude", "codex", "agy", "devin"]
    assert all(c.split()[-3:] == ARGS and "uvx" in c.split() and "youmeant" in c.split()[:-1] for c in commands)
    assert len(configs) == 5
    assert all(c["command"] == "uvx" and c["args"] == ARGS for c in configs)


def test_package_starts_the_server():
    scripts = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["scripts"]
    assert EntryPoint("youmeant", scripts["youmeant"], "console_scripts").load() == server.mcp.run
