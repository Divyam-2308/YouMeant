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

SAID = "This page doesn't look good, fix it."
BETTER = "Add more padding inside the lead cards. Fix the alignment of the titles."
MISSING = ["The place: the lead cards"]


@pytest.fixture(autouse=True)
def home(tmp_path, monkeypatch):
    monkeypatch.setattr(server, "TASTE", tmp_path / "home" / "taste.json")
    monkeypatch.setattr(server.webbrowser, "open", lambda link: True)


@pytest.fixture
def anyio_backend():
    return "asyncio"


def show(field="web", said=SAID, better=BETTER, words=("padding", "alignment"), missing=MISSING):
    return server.show_prompt(field, said, better, list(words), missing)


def read(link):
    with urllib.request.urlopen(link) as r:
        return r.read().decode()


def post(link, body):
    request = urllib.request.Request(link, json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(request) as r:
        return r.status


def test_every_pack_word_is_complete_and_unique():
    assert {"web", "video"} <= set(server.PACKS)
    for words in server.PACKS.values():
        assert len({w["word"] for w in words}) == len(words)
        for w in words:
            assert set(w) == {"word", "means", "people_say", "tell_ai"} and all(w.values())


# The better prompt

def test_page_shows_both_prompts_the_gaps_and_the_words():
    text = read(show()["link"]).split("const data = ")[1].split(";\n")[0]
    data = json.loads(text)
    assert (data["said"], data["better"], data["missing"]) == (SAID, BETTER, MISSING)
    assert [w["word"] for w in data["words"]] == ["padding", "alignment"] and data["words"][0]["means"]


def test_approved_prompt_keeps_the_edits_and_saves_only_the_words_in_it():
    shown = show()
    edited = "Add more Padding inside the big cards only."
    assert post(shown["link"], {"prompt": f" {edited} "}) == 200
    answer = server.get_prompt(shown["id"])
    assert (answer["status"], answer["prompt"]) == ("approved", edited)
    [saved] = server.get_words("web")["earlier"]
    assert (saved["said"], saved["words"]) == (SAID, ["padding"])  # the user removed alignment
    assert [w["word"] for w in server.my_words()] == ["padding"]
    assert server.get_words("video")["earlier"] == []

    with pytest.raises(urllib.error.HTTPError, match="404"):  # a second answer must not change the first
        post(shown["link"], {"prompt": "Something different"})
    assert server.get_prompt(shown["id"])["prompt"] == edited


def test_correction_returns_the_users_words_and_saves_nothing():
    shown = show()
    post(shown["link"], {"correction": "I mean the order of the list"})
    answer = server.get_prompt(shown["id"])
    assert (answer["status"], answer["user_said"]) == ("not_right", "I mean the order of the list")
    assert "Change nothing" in answer["instruction"] and "prompt" not in answer
    assert server.load_entries() == []


@pytest.mark.parametrize("body", [
    {}, [], [1], {"prompt": "  "}, {"correction": ""}, {"prompt": 5}, {"other": "x"},
    {"prompt": "a", "correction": "b"}, {"prompt": "x" * 4001}])
def test_bad_answers_are_refused_and_not_saved(body):
    shown = show()
    with pytest.raises(urllib.error.HTTPError, match="400"):
        post(shown["link"], body)
    assert server.load_entries() == [] and not server.REVIEWS[shown["id"]].done.is_set()


def test_long_text_in_any_language_is_accepted():
    shown = show()
    post(shown["link"], {"prompt": "अ" * 1500})
    assert server.get_prompt(shown["id"])["prompt"] == "अ" * 1500


def test_html_in_a_prompt_cannot_run():
    attack = "</script><script>alert(1)</script>"
    page = read(show(said=attack, better=f"padding {attack}", words=["padding"], missing=[attack])["link"])
    assert "<script>alert" not in page and page.count("</script>") == 1


@pytest.mark.parametrize("change, text", [
    ({"field": "cooking"}, "No word pack"),
    ({"words": ["pacing"]}, "Not in the 'web' pack: pacing"),
    ({"words": ["contrast"]}, "does not contain: contrast"),
    ({"better": "x" * 1001, "words": []}, "1001 characters"),
    ({"better": " ", "words": []}, "better prompt"),
    ({"said": " "}, "first prompt"),
    ({"missing": []}, "1 to 3 lines"),
    ({"missing": ["a", "b", "c", "d"]}, "1 to 3 lines"),
    ({"missing": [" "]}, "1 to 3 lines"),
])
def test_wrong_prompts_get_a_clear_error(change, text):
    with pytest.raises(ToolError, match=text):
        show(**change)


@pytest.mark.parametrize("text, word, found", [
    ("Add an Error\nstate", "error state", True),
    ("Add margins", "margin", True),
    ("a household item", "hold", False),
])
def test_mentions_finds_whole_words(text, word, found):
    assert server.mentions(text, word) is found


def test_words_from_older_versions_are_still_there():
    old = {"date": "2026-12-24", "field": "web", "passed": [], "said": "messy"}
    for picked in ("padding", None, "current version"):
        server.save_entry({**old, "picked": picked})
    server.save_entry({"date": "2026-12-25", "field": "web", "said": "messy", "words": ["layout", "padding"]})
    assert [w["word"] for w in server.my_words()] == ["padding", "layout"]


# The questions

PLACE = {"question": "Which part feels wrong?", "topic": "the place", "answers": [{"text": "The lead cards"}, {"text": "The filters"}]}
PROBLEM = {"question": "What is wrong with it?", "topic": "the problem", "answers": [
    {"text": "The text is too close to the edge", "word": "padding"},
    {"text": "The urgent leads are not first", "word": "priority order"}]}
KEEP = {"question": "What must stay?", "topic": "what must stay", "answers": [{"text": "The colors"}, {"text": "Nothing"}]}
PADDING = "The text is too close to the edge (padding)"


async def ask(answer=None, questions=(PLACE, PROBLEM), mode="auto"):
    """Call ask_meaning as an AI app. answer=None means that the app has no forms."""
    seen = []

    async def form(context, params):
        seen.append(params)
        return answer

    async with Client(server.mcp, mode=mode, elicitation_callback=form if answer else None) as ai:
        result = await ai.call_tool("ask_meaning", {"field": "web", "said": SAID, "questions": list(questions)})
    return result, seen


def accept(*answers, more=""):
    return ElicitResult(action="accept", content={**{f"answer_{n}": a for n, a in enumerate(answers, 1)}, "more": more})


@pytest.mark.anyio
@pytest.mark.parametrize("mode", ["auto", "legacy"])  # new and old AI apps
@pytest.mark.parametrize("questions, answers", [
    ([PROBLEM], [PADDING]),
    ([PLACE, PROBLEM], ["The lead cards", PADDING]),
    ([PLACE, PROBLEM, KEEP], ["The lead cards", PADDING, "The colors"]),
])
async def test_one_form_returns_all_answers(questions, answers, mode):
    result, [form] = await ask(accept(*answers, more="only the big cards"), questions, mode)
    assert SAID in form.message
    fields = form.requested_schema["properties"]
    assert [fields[f"answer_{n}"]["title"] for n in range(1, len(questions) + 1)] == [q["question"] for q in questions]
    assert fields[f"answer_{questions.index(PROBLEM) + 1}"]["enum"] == [
        PADDING, "The urgent leads are not first (priority order)", server.NOT_SURE, server.NONE]
    reply = json.loads(result.content[0].text)
    assert [a["answer"] for a in reply["answers"]] == answers
    assert (reply["status"], reply["user_said"], reply["add_to_prompt"]) == ("answered", "only the big cards", [])
    assert "Change nothing" in reply["instruction"] and "show_prompt" in reply["instruction"]
    assert server.load_entries() == []  # only an approved prompt is saved


@pytest.mark.anyio
async def test_a_part_that_the_user_does_not_know_goes_into_the_prompt():
    result, _ = await ask(accept("The lead cards", server.NOT_SURE))
    reply = json.loads(result.content[0].text)
    assert reply["status"] == "answered"
    assert reply["add_to_prompt"] == ["I am not sure about the problem. Give me two options before you change it."]


@pytest.mark.anyio
@pytest.mark.parametrize("answer, status, text", [
    (accept(server.NOT_SURE, server.NOT_SURE), "not_sure", "easier questions"),
    (accept(server.NONE, server.NONE), "none", "one plain question"),
    (accept(server.NONE, server.NOT_SURE), "none", "one plain question"),
    (accept(server.NONE, server.NONE, more="the colors"), "answered", "own words"),
    (ElicitResult(action="decline"), "closed", "Ask in the chat"),
    (ElicitResult(action="cancel"), "closed", "Ask in the chat"),
    (None, "ask_in_chat", "wait for the answers"),
])
async def test_no_answer_ever_starts_a_change(answer, status, text):
    result, _ = await ask(answer)
    reply = json.loads(result.content[0].text)
    assert reply["status"] == status and text in reply["instruction"] and "Change nothing" in reply["instruction"]
    assert server.load_entries() == []
    if answer is None:
        assert f"2. What is wrong with it?\n   a) {PADDING}\n" in reply["questions"]
        assert reply["questions"].endswith(f"   d) {server.NONE}")


@pytest.mark.anyio
@pytest.mark.parametrize("questions, text", [
    ([], "1 to 3 questions"),
    ([PLACE, PROBLEM, KEEP, PLACE], "1 to 3 questions"),
    ([{**PROBLEM, "answers": PROBLEM["answers"][:1]}], "2 or 3 different answers"),
    ([{**PROBLEM, "answers": PROBLEM["answers"][:1] * 2}], "2 or 3 different answers"),
    ([PLACE], "needs a word from the pack"),
    ([{**PROBLEM, "answers": [{"text": "Too slow", "word": "pacing"}, {"text": "Too pale"}]}], "Not in the 'web' pack: pacing"),
])
async def test_bad_questions_get_a_clear_error_and_the_user_sees_nothing(questions, text):
    result, seen = await ask(accept(PADDING), questions)
    assert result.is_error and text in result.content[0].text and seen == []


@pytest.mark.anyio
async def test_works_over_mcp_like_a_real_ai_app(tmp_path):
    # BROWSER replaces the real browser with a script that saves the link. shlex.join keeps Windows paths intact:
    # without it, the command fails and Python opens the link in the real browser.
    fake = tmp_path / "fake_browser.py"
    fake.write_text("import pathlib, sys\npathlib.Path(__file__).with_name('opened.txt').write_text(sys.argv[1])")
    params = StdioServerParameters(command=sys.executable, args=[server.__file__],
                                   env={"YOUMEANT_HOME": str(tmp_path), "BROWSER": shlex.join([sys.executable, str(fake)]) + " %s"})
    prompt = {"field": "video", "said": "it moves like a robot", "better": "Use easing on the title.", "missing": ["The place: the title"]}
    async with Client(params) as ai:
        assert {t.name for t in (await ai.list_tools()).tools} == {"get_words", "ask_meaning", "show_prompt", "get_prompt", "my_words"}

        wrong = await ai.call_tool("show_prompt", {**prompt, "words": ["hook"]})
        assert wrong.is_error and "does not contain: hook" in wrong.content[0].text  # the AI can correct itself

        result = await ai.call_tool("show_prompt", {**prompt, "words": ["easing"]})
        shown = json.loads(result.content[0].text)
        assert (tmp_path / "opened.txt").read_text() == shown["link"]  # the real browser stayed closed
        post(shown["link"], {"prompt": "Use easing on the title and the logo."})
        answer = json.loads((await ai.call_tool("get_prompt", {"id": shown["id"]})).content[0].text)
        assert answer["prompt"] == "Use easing on the title and the logo."
