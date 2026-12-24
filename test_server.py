import json
import shlex
import sys
import urllib.error
import urllib.request

import pytest
from mcp import Client, StdioServerParameters
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ElicitResult

import server
from server import Choice

NOW = Choice(html="<p>now</p>")
A = Choice(html="<p>a</p></script><script>alert(1)</script>", word="padding", instruction="Set padding to 24px.")
B = Choice(html="<p>b</p>", word="alignment", instruction="Align to the left.")


@pytest.fixture(autouse=True)
def home(tmp_path, monkeypatch):
    monkeypatch.setattr(server, "TASTE", tmp_path / "home" / "taste.json")
    monkeypatch.setattr(server.webbrowser, "open", lambda link: True)


def post(link, body):
    request = urllib.request.Request(link, json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(request) as r:
        return json.load(r)


def test_every_pack_word_is_complete_and_unique():
    assert {"web", "video"} <= set(server.PACKS)
    for words in server.PACKS.values():
        assert len({w["word"] for w in words}) == len(words)
        for w in words:
            assert set(w) == {"word", "means", "people_say", "tell_ai"} and all(w.values())


def test_pick_teaches_the_word_and_is_remembered():
    shown = server.show_choices("web", "Which one?", [NOW, A, B])
    page = urllib.request.urlopen(shown["link"]).read().decode()
    assert "padding" not in page.split("const data = ")[1].split("\n")[0]  # the page must not spoil the test
    assert "</script><script>alert" not in page

    assert post(shown["link"], {"pick": 1, "said": " nicer "})["word"] == "padding"
    answer = server.get_choice(shown["id"])
    assert (answer["status"], answer["instruction"], answer["user_said"]) == ("picked", "Set padding to 24px.", "nicer")
    assert [w["word"] for w in server.my_words()] == ["padding"]
    taste = server.get_words("web")["taste"]
    assert (taste[0]["picked"], taste[0]["passed"]) == ("padding", ["alignment"])
    assert server.get_words("video")["taste"] == []

    with pytest.raises(urllib.error.HTTPError, match="404"):  # a second pick must not change the first
        post(shown["link"], {"pick": 2, "said": ""})


@pytest.mark.parametrize("pick, text", [(None, "picked none"), (0, "current version")])
def test_none_and_now_teach_no_word(pick, text):
    shown = server.show_choices("web", "Which one?", [NOW, A, B])
    assert post(shown["link"], {"pick": pick, "said": "all too dark"}) is None
    answer = server.get_choice(shown["id"])
    assert text in answer["instruction"] and answer["user_said"] == "all too dark"
    assert server.my_words() == []
    assert server.load_picks()[0]["picked"] == (None if pick is None else "current version")


def test_now_without_words_makes_the_ai_ask():
    shown = server.show_choices("web", "Which one?", [NOW, A])
    post(shown["link"], {"pick": 0, "said": ""})
    assert "Change nothing yet" in server.get_choice(shown["id"])["instruction"]


@pytest.mark.parametrize("body", [{"pick": 9, "said": ""}, {"pick": -1, "said": ""}, {"pick": True, "said": ""}, {"pick": 1}, []])
def test_bad_answers_are_refused_and_not_saved(body):
    shown = server.show_choices("web", "Which one?", [NOW, A])
    with pytest.raises(urllib.error.HTTPError, match="400"):
        post(shown["link"], body)
    assert server.load_picks() == []


@pytest.mark.parametrize("field, choices, text", [
    ("cooking", [NOW, A], "No word pack"),
    ("web", [A], "2 to 4"),
    ("web", [A, A], "different word"),
    ("web", [NOW, Choice(html="x", word="pacing", instruction="y")], "Not in the 'web' pack: pacing"),
    ("web", [NOW, Choice(html="x", word="padding")], "needs an instruction"),
])
def test_wrong_choices_get_a_clear_error(field, choices, text):
    with pytest.raises(ToolError, match=text):
        server.show_choices(field, "Which one?", choices)


GUESSES = [
    {"word": "padding", "question": "Is the space inside the cards too small?", "instruction": "Set card padding to 24px."},
    {"word": "layout", "question": "Are the parts in the wrong place?", "instruction": "Move the leads to the top."},
]
PADDING = "Is the space inside the cards too small? (padding)"


async def ask(answer=None, guesses=GUESSES, mode="auto"):
    """Call ask_meaning as an AI app. answer=None means that the app has no forms."""
    seen = []

    async def form(context, params):
        seen.append(params)
        return answer

    async with Client(server.mcp, mode=mode, elicitation_callback=form if answer else None) as ai:
        result = await ai.call_tool("ask_meaning", {"field": "web", "said": "it looks messy", "guesses": guesses})
    return result, seen


def accept(meaning, more=""):
    return ElicitResult(action="accept", content={"meaning": meaning, "more": more})


@pytest.mark.anyio
@pytest.mark.parametrize("mode", ["auto", "legacy"])  # new and old AI apps
async def test_right_guess_gives_the_instruction_and_is_remembered(mode):
    result, [question] = await ask(accept(PADDING, "only the big cards"), mode=mode)
    assert "it looks messy" in question.message
    assert question.requested_schema["properties"]["meaning"]["enum"] == [
        PADDING, "Are the parts in the wrong place? (layout)", server.NOT_SURE, server.SOMETHING_ELSE]
    answer = json.loads(result.content[0].text)
    assert (answer["instruction"], answer["user_said"]) == ("Set card padding to 24px.", "only the big cards")
    [saved] = server.get_words("web")["taste"]
    assert (saved["said"], saved["picked"], saved["passed"]) == ("it looks messy / only the big cards", "padding", ["layout"])
    assert [w["word"] for w in server.my_words()] == ["padding"]


@pytest.mark.anyio
@pytest.mark.parametrize("answer, status, text, saved", [
    (accept(server.NOT_SURE), "not_sure", "show_choices", 0),
    (accept(server.SOMETHING_ELSE, "the colors"), "something_else", "new guesses", 1),
    (accept(server.SOMETHING_ELSE), "something_else", "Change nothing", 1),
    (ElicitResult(action="decline"), "closed", "Change nothing", 0),
    (ElicitResult(action="cancel"), "closed", "Change nothing", 0),
    (None, "ask_in_chat", "wait", 0),
])
async def test_other_answers_never_start_a_change(answer, status, text, saved):
    result, _ = await ask(answer)
    reply = json.loads(result.content[0].text)
    assert reply["status"] == status and text in reply["instruction"]
    assert "24px" not in reply["instruction"] and server.my_words() == []
    assert len(server.load_picks()) == saved
    if answer is None:
        assert f"1. {PADDING}" in reply["question"] and f"4. {server.SOMETHING_ELSE}" in reply["question"]


@pytest.mark.anyio
@pytest.mark.parametrize("guesses, text", [
    (GUESSES[:1], "2 or 3 guesses"),
    ([GUESSES[0], GUESSES[0]], "different word"),
    ([GUESSES[0], {**GUESSES[1], "word": "pacing"}], "Not in the 'web' pack: pacing"),
])
async def test_bad_guesses_get_a_clear_error_and_no_question(guesses, text):
    result, seen = await ask(accept(PADDING), guesses)
    assert result.is_error and text in result.content[0].text and seen == []


@pytest.mark.anyio
async def test_works_over_mcp_like_a_real_ai_app(tmp_path):
    # BROWSER replaces the real browser with a script that saves the link. shlex.join keeps Windows paths intact:
    # without it, the command fails and Python opens the link in the real browser.
    fake = tmp_path / "fake_browser.py"
    fake.write_text("import pathlib, sys\npathlib.Path(__file__).with_name('opened.txt').write_text(sys.argv[1])")
    params = StdioServerParameters(command=sys.executable, args=[server.__file__],
                                   env={"YOUMEANT_HOME": str(tmp_path), "BROWSER": shlex.join([sys.executable, str(fake)]) + " %s"})
    choices = [{"html": "<p>now</p>"}, {"html": "<p>x</p>", "word": "easing", "instruction": "Use ease-out."}]
    async with Client(params) as ai:
        assert {t.name for t in (await ai.list_tools()).tools} == {"get_words", "ask_meaning", "show_choices", "get_choice", "my_words"}

        wrong = await ai.call_tool("show_choices", {"field": "web", "question": "Which one?", "choices": choices})
        assert wrong.is_error and "Not in the 'web' pack: easing" in wrong.content[0].text  # the AI can correct itself

        result = await ai.call_tool("show_choices", {"field": "video", "question": "Which one?", "choices": choices})
        shown = json.loads(result.content[0].text)
        assert (tmp_path / "opened.txt").read_text() == shown["link"]  # the real browser stayed closed
        post(shown["link"], {"pick": 1, "said": ""})
        answer = json.loads((await ai.call_tool("get_choice", {"id": shown["id"]})).content[0].text)
        assert answer["instruction"] == "Use ease-out."


@pytest.fixture
def anyio_backend():
    return "asyncio"
