"""Every connect button, command and JSON block on the page must start the same server."""
import base64
import json
import re
import tomllib
from html.parser import HTMLParser
from importlib.metadata import EntryPoint
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

import pytest

import server

ROOT = Path(__file__).parent
ARGS = ["--from", "git+https://github.com/Divyam-2308/YouMeant", "youmeant"]
AGY = f'agy mcp add youmeant "--" uvx {" ".join(ARGS)}'
CLAUDE = f'claude mcp add --scope user youmeant "--" uvx {" ".join(ARGS)}'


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


HTML = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
PAGE = Page()
PAGE.feed(HTML)


def test_connect_buttons():
    _, cursor, vscode, _, _ = PAGE.links
    query = parse_qs(urlsplit(cursor).query)
    assert query["name"] == ["youmeant"]
    assert json.loads(base64.b64decode(query["config"][0], validate=True)) == {"command": "uvx", "args": ARGS}
    assert json.loads(unquote(vscode.removeprefix("vscode:mcp/install?"))) == {"name": "youmeant", "command": "uvx", "args": ARGS}


def test_message_buttons():
    codex = next(b for b in PAGE.blocks if b.startswith("codex "))
    for link, start, command in [(PAGE.links[0], "claude://code/new?q=", CLAUDE), (PAGE.links[3], "codex://new?prompt=", codex),
                                 (PAGE.links[4], "antigravity://open?prompt=", AGY)]:
        assert link.startswith(start) and "+" not in link  # these tools may not read "+" as a space
        message = unquote(link.removeprefix(start))
        assert len(message) < 5000
        assert command in message.splitlines()[2]
        assert "ask me first" in message
    guides = re.findall(r"<pre data-message>(.*?)</pre>", HTML, re.S)
    assert guides == [unquote(PAGE.links[n].partition("=")[2]).strip() for n in (0, 4)]  # each guide shows the message of its card
    assert "claude-cli:" not in HTML and not any(b.startswith(("claude ", "agy ")) for b in PAGE.blocks)  # no terminal for these two


def test_commands_and_json():
    commands = [b for b in PAGE.blocks if not b.startswith("{")]
    configs = [json.loads(b)["mcpServers"]["youmeant"] for b in PAGE.blocks if b.startswith("{")]
    assert [c.split()[0] for c in commands] == ["codex", "devin"]
    assert all(c.split()[-3:] == ARGS and "uvx" in c.split() and "youmeant" in c.split()[:-1] for c in commands)
    assert len(configs) == 5
    assert all(c["command"] == "uvx" and c["args"] == ARGS for c in configs)


def test_video():
    video = re.search(r"<video (.*?)></video>", HTML)[1]
    assert {"muted", "loop", "playsinline", "controls", 'preload="none"'} <= set(video.split()) and "autoplay" not in video
    for name in re.findall(r'(?:src|poster)="(.*?)"', video):
        assert 0 < (ROOT / "docs" / name).stat().st_size <= 2_000_000


def test_package_starts_the_server():
    scripts = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["scripts"]
    assert EntryPoint("youmeant", scripts["youmeant"], "console_scripts").load() == server.mcp.run


@pytest.mark.parametrize("pick", ["add", "new"])
def test_example_is_what_youmeant_really_does(pick, tmp_path, monkeypatch):
    """YouMeant must accept the question on the page and return the same note."""
    monkeypatch.setattr(server, "TASTE", tmp_path / "taste.json")
    text = lambda html: re.sub(r"<[^>]+>", "", html).strip()
    demo = HTML[HTML.index('<div class="demo">'):HTML.index('<section id="connect"')]
    question = text(re.search(r"<legend>.*?</span>(.*?)</legend>", demo)[1])
    notes = {n: re.search(rf'<div class="r-{n}">(.*?)</div>', demo, re.S)[1] for n in ("add", "new")}
    parts = {n: re.findall(r"<h3>.*?</h3>\s*<p>(.*?)</p>", note, re.S) for n, note in notes.items()}
    labels = {n: re.search(rf'for="a-{n}">(.*?)</label>', demo)[1] for n in notes}
    answers = []
    for n, (understood, word, _) in parts.items():
        name, means = re.fullmatch(r"<strong>(.*?)\.</strong> (.*)", word).groups()
        shown, term = re.fullmatch(r"(.*) \((.*)\)", labels[n]).groups()
        assert name.casefold() == term
        answers.append(server.Answer(text=shown, word=server.Word(name=term, means=means), sentence=re.search("<mark>(.*?)</mark>", understood)[1]))
    call = {"said": text(re.search(r'<p class="said hand">(.*?)</p>', demo)[0]), "start": text(parts[pick][0].split("<mark>")[0]),
            "questions": [server.Question(question=question, topic="where the reminders belong", answers=answers)], "missing": parts[pick][2]}
    chat = server.ChatAnswers(picked=[labels[pick]])
    assert server.ask_user(**call, chat_answers=chat, ctx=None) is None  # an example that YouMeant refuses raises here
    ready = json.loads(server.ask_meaning(**call, answer=None, chat_answers=chat).content[0].text)
    assert ready["status"] == "ready"
    assert ready["prompt"] == text(parts[pick][0])
    assert demo.count('class="asks">YouMeant asks<') == 1 and demo.count('class="asks">YouMeant note<') == 2
