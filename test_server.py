import json
import sys

import pytest
from mcp import Client, StdioServerParameters
from mcp.types import ElicitResult

import server

SAID = "This page doesn't look good, fix it."
START = "Change only this on the leads page."
MISSING = "the place and the exact problem."
PAD = "Add more padding inside the lead cards, so the text does not touch the edges."
KEEP_COLORS = "Keep the colors."
PADDING = "Text is too close to the card edge (padding)"
ORDER = "Urgent leads are not first (priority order)"
PROBLEM = {"question": "What is wrong with the leads page?", "topic": "the problem", "answers": [
    {"text": "Text is too close to the card edge", "word": "padding", "sentence": PAD},
    {"text": "Urgent leads are not first", "word": "priority order", "sentence": "Sort the leads by priority order, so the urgent ones come first."}]}
KEEP = {"question": "What must stay the same?", "topic": "what must stay", "answers": [
    {"text": "The colors", "sentence": KEEP_COLORS}, {"text": "Nothing", "sentence": "You can change everything."}]}


@pytest.fixture(autouse=True)
def home(tmp_path, monkeypatch):
    monkeypatch.setattr(server, "TASTE", tmp_path / "home" / "taste.json")


@pytest.fixture
def anyio_backend():
    return "asyncio"


async def ask(answer=None, questions=(PROBLEM, KEEP), mode="auto", **changes):
    """Call ask_meaning as an AI app. answer=None means that the app has no forms."""
    seen = []

    async def form(context, params):
        seen.append(params)
        return answer

    args = {"field": "web", "said": SAID, "start": START, "questions": list(questions), "missing": MISSING, **changes}
    async with Client(server.mcp, mode=mode, elicitation_callback=form if answer else None) as ai:
        result = await ai.call_tool("ask_meaning", args)
    return result, seen


async def reply(*args, **kwargs):
    result, _ = await ask(*args, **kwargs)
    assert not result.is_error, result.content[0].text
    return json.loads(result.content[0].text)


def accept(*answers, more=""):
    return ElicitResult(action="accept", content={**{f"answer_{n}": a for n, a in enumerate(answers, 1)}, "more": more})


def test_every_pack_word_is_complete_unique_and_fits_in_an_answer():
    assert {"web", "video"} <= set(server.PACKS)
    for words in server.PACKS.values():
        assert len({w["word"] for w in words}) == len(words)
        for w in words:
            assert set(w) == {"word", "means", "people_say", "tell_ai"} and all(w.values())
            assert len(w["word"]) + 3 <= server.MAX_LABEL - 20  # room for the plain words


@pytest.mark.anyio
@pytest.mark.parametrize("mode", ["auto", "legacy"])  # new and old AI apps
@pytest.mark.parametrize("questions, answers, prompt", [
    ([PROBLEM], [PADDING], f"{START} {PAD}"),
    ([PROBLEM, KEEP], [PADDING, "The colors"], f"{START} {PAD} {KEEP_COLORS}"),
])
async def test_one_form_gives_the_clear_prompt_and_the_note(questions, answers, prompt, mode):
    result, [form] = await ask(accept(*answers), questions, mode)
    fields = form.requested_schema["properties"]
    assert SAID in form.message
    assert [fields[f"answer_{n}"]["title"] for n in range(1, len(questions) + 1)] == [q["question"] for q in questions]
    assert fields["answer_1"]["enum"] == [PADDING, ORDER, server.NOT_SURE, server.NONE]
    answer = json.loads(result.content[0].text)
    assert (answer["status"], answer["prompt"]) == ("ready", prompt)
    assert answer["final_message_template"] == (f"**I understood:** {prompt}\n\n"
                              "**New word:** padding. The space inside a box, between its edge and its content.\n\n"
                              f"**Next time, add:** {MISSING}\n\n**Done:** [your summary of the work]")
    [saved] = server.get_words("web")["earlier"]
    assert (saved["said"], saved["words"]) == (SAID, ["padding"])
    assert [w["word"] for w in server.my_words()] == ["padding"] and server.get_words("video")["earlier"] == []


def test_word_is_in_the_answer_only_once():
    answer = server.Answer(text="Text is too close to the card edge (padding)", word="padding", sentence=PAD)
    assert answer.label == PADDING


@pytest.mark.anyio
async def test_long_first_prompt_is_short_in_the_form_and_complete_in_the_saved_data():
    _, [form] = await ask(accept(PADDING, "The colors"), said="make it better " * 50)
    assert len(form.message) < 80 and server.load_entries()[0]["said"] == "make it better " * 50


@pytest.mark.anyio
async def test_a_part_that_the_user_does_not_know_asks_for_two_options():
    answer = await reply(accept(PADDING, server.NOT_SURE))
    assert answer["prompt"] == f"{START} {PAD} I am not sure about what must stay. Give me two options before you change it."
    assert "Do the clear part first" in answer["instruction"]


@pytest.mark.anyio
async def test_own_words_are_in_the_prompt_without_changes():
    more = "only the BIG cards, plz\nnot the small ones"
    assert (await reply(accept(PADDING, server.NONE, more=more)))["prompt"] == f"{START} {PAD} I also want to say: {more}"
    answer = await reply(accept(server.NONE, server.NONE, more=more))
    assert answer["prompt"] == f"{START} I also want to say: {more}" and "New word" not in answer["final_message_template"]
    assert len(server.load_entries()) == 1  # an answer without a picked meaning is not saved


@pytest.mark.anyio
@pytest.mark.parametrize("answer, status, text", [
    (accept(server.NOT_SURE, server.NOT_SURE), "not_sure", "easier questions"),
    (accept(server.NONE, server.NONE), "none", "one plain question"),
    (accept(server.NONE, server.NOT_SURE), "none", "one plain question"),
    (ElicitResult(action="decline"), "closed", "Ask in the chat"),
    (ElicitResult(action="cancel"), "closed", "Ask in the chat"),
    (None, "ask_in_chat", "wait for the answers"),
])
async def test_no_useful_answer_never_starts_a_change(answer, status, text):
    result = await reply(answer)
    assert result["status"] == status and text in result["instruction"] and "Change nothing" in result["instruction"]
    assert "prompt" not in result and "final_message_template" not in result and server.load_entries() == []


@pytest.mark.anyio
async def test_learned_word_is_not_new_again():
    await ask(accept(PADDING, "The colors"))
    assert "New word" not in (await reply(accept(PADDING, "The colors")))["final_message_template"]
    assert "**New word:** priority order." in (await reply(accept(ORDER, "The colors")))["final_message_template"]


@pytest.mark.anyio
async def test_two_new_words_are_in_one_note():
    second = {**KEEP, "answers": [{"text": "Too pale", "word": "contrast", "sentence": "Increase the contrast."}, KEEP["answers"][0]]}
    note = (await reply(accept(PADDING, "Too pale (contrast)"), [PROBLEM, second]))["final_message_template"]
    assert "**New words:** padding. " in note and " · contrast. " in note


@pytest.mark.anyio
@pytest.mark.parametrize("with_form", [True, False])
async def test_chat_answers_give_the_same_result_as_the_form(with_form):
    form = await reply(accept(PADDING, server.NOT_SURE, more="big cards"))
    server.save_entries([])
    asked = await reply(None)
    assert asked["questions"].startswith(f"1. {PROBLEM['question']}\n   a) {PADDING}\n") and asked["questions"].endswith(f"   d) {server.NONE}")
    result, seen = await ask(accept(ORDER, "Nothing") if with_form else None,
                             chat_answers={"picked": [PADDING, server.NOT_SURE], "more": "big cards"})
    assert json.loads(result.content[0].text) == form and seen == []  # no second question


@pytest.mark.anyio
async def test_wrong_note_is_forgotten_and_older_entries_stay():
    def saved():
        return [(e["said"], e["words"]) for e in server.load_entries()]

    await ask(accept(PADDING, "The colors"), said="older")
    await ask(accept(PADDING, "The colors"))
    await ask(None, wrong_before=True)  # the answers come in the next call
    assert len(saved()) == 2
    await ask(None, wrong_before=True, chat_answers={"picked": [ORDER, "The colors"]})
    assert saved() == [("older", ["padding"]), (SAID, ["priority order"])]
    await ask(ElicitResult(action="decline"), wrong_before=True)
    assert saved() == [("older", ["padding"])]
    await ask(accept(server.NONE, server.NONE, more="colors"))  # this note saves nothing
    await ask(accept(ORDER, "The colors"), wrong_before=True)
    assert saved() == [("older", ["padding"]), (SAID, ["priority order"])]


ANSWERS = PROBLEM["answers"]


@pytest.mark.anyio
@pytest.mark.parametrize("changes, text", [
    ({"field": "cooking"}, "No word pack"),
    ({"questions": []}, "1 or 2 questions"),
    ({"questions": [PROBLEM, KEEP, KEEP]}, "1 or 2 questions"),
    ({"questions": [{**PROBLEM, "answers": ANSWERS[:1]}]}, "2 or 3 different answers"),
    ({"questions": [{**PROBLEM, "answers": ANSWERS[:1] * 2}]}, "2 or 3 different answers"),
    ({"questions": [KEEP]}, "needs a word from the pack"),
    ({"questions": [{**PROBLEM, "answers": [ANSWERS[0], {"text": "Slow", "word": "pacing", "sentence": "Fix the pacing."}]}]}, "Not in the 'web' pack: pacing"),
    ({"questions": [{**PROBLEM, "answers": [ANSWERS[0], {**ANSWERS[1], "text": "x" * 40}]}]}, "Too long"),
    ({"questions": [{**PROBLEM, "answers": [ANSWERS[0], {**ANSWERS[1], "sentence": "Sort the list."}]}]}, "Missing: priority order"),
    ({"start": " "}, "cannot be empty"),
    ({"chat_answers": {"picked": [PADDING]}}, "one answer in chat_answers for each"),
    ({"chat_answers": {"picked": ["the edge", "The colors"]}}, "'the edge' is not an answer"),
])
async def test_wrong_input_gets_a_clear_error_and_the_user_sees_no_form(changes, text):
    result, seen = await ask(accept(PADDING, "The colors"), **changes)
    assert result.is_error and text in result.content[0].text and seen == [] and server.load_entries() == []


@pytest.mark.parametrize("text, word, found", [
    ("Add an Error\nstate", "error state", True),
    ("Add margins", "margin", True),
    ("a household item", "hold", False),
])
def test_mentions_finds_whole_words(text, word, found):
    assert server.mentions(text, word) is found


def test_words_from_older_versions_are_still_there():
    old = {"date": "2026-12-24", "field": "web", "passed": [], "said": "messy"}
    server.save_entries([*({**old, "picked": p} for p in ("padding", None, "current version")),
                         {"date": "2026-12-25", "field": "web", "said": "messy", "words": ["layout", "padding"]}])
    assert [w["word"] for w in server.my_words()] == ["padding", "layout"]


@pytest.mark.anyio
async def test_works_over_mcp_like_a_real_ai_app(tmp_path):
    params = StdioServerParameters(command=sys.executable, args=[server.__file__], env={"YOUMEANT_HOME": str(tmp_path)})
    async with Client(params) as ai:
        assert {t.name for t in (await ai.list_tools()).tools} == {"get_words", "ask_meaning", "my_words"}
        args = {"field": "web", "said": SAID, "start": START, "questions": [PROBLEM], "missing": MISSING}
        asked = json.loads((await ai.call_tool("ask_meaning", args)).content[0].text)
        assert asked["status"] == "ask_in_chat"
        ready = json.loads((await ai.call_tool("ask_meaning", {**args, "chat_answers": {"picked": [PADDING]}})).content[0].text)
        assert ready["prompt"] == f"{START} {PAD}"
    assert json.loads((tmp_path / "taste.json").read_text(encoding="utf-8"))[0]["words"] == ["padding"]
