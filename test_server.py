import json
import re
import shutil
import sys

import pytest
from mcp import Client, StdioServerParameters
from mcp.types import ElicitResult

import server

SAID = "The app should check if a business website is outdated."
START = "Build the check that decides if a business website is outdated."
MISSING = "which mistake is worse."
AVOID = "Avoid false positives: if the result is not clear, do not call the site outdated."
POINTS = "Give points for each sign."
MEANS = "The check says yes, but the true answer is no."
ASSUMED = ("**I also assumed:** [each choice that changes the result and that the user did not say or see in the work: "
           "3 short sentences or fewer, in their language, or 'nothing']")
GOOD_SITE = "Calling a good site outdated (false positive)"  # exactly 45 characters
OLD_SITE = "Missing an outdated site (false negative)"
MISTAKE = {"question": "Which mistake is worse?", "topic": "which mistake is worse", "answers": [
    {"text": "Calling a good site outdated", "word": {"name": "false positive", "means": MEANS}, "sentence": AVOID},
    {"text": "Missing an outdated site", "word": {"name": "false negative", "means": "The check says no, but the true answer is yes."},
     "sentence": "Avoid false negatives: call the site outdated if you are not sure."}]}
DECIDE = {"question": "How should the app decide?", "topic": "how to decide", "answers": [
    {"text": "Points for many signs", "sentence": POINTS}, {"text": "One clear sign", "sentence": "One clear sign is enough."}]}
ANSWERS = MISTAKE["answers"]


def with_answer(**changes):
    """The question about the mistake, with a change in its second answer."""
    return [{**MISTAKE, "answers": [ANSWERS[0], {**ANSWERS[1], **changes}]}]


def with_word(name, means, size=20):
    """The same, but the text of the second answer is `size` characters."""
    return with_answer(text="x" * size, word={"name": name, "means": means}, sentence=f"Change the {name}.")


@pytest.fixture(autouse=True)
def home(tmp_path, monkeypatch):
    monkeypatch.setattr(server, "TASTE", tmp_path / "home" / "taste.json")


@pytest.fixture
def anyio_backend():
    return "asyncio"


async def ask(answer=None, questions=(MISTAKE, DECIDE), mode="auto", **changes):
    """Call ask_meaning as an AI app. answer=None means that the app has no forms."""
    seen = []

    async def form(context, params):
        seen.append(params)
        return answer

    args = {"said": SAID, "start": START, "questions": list(questions), "missing": MISSING, **changes}
    async with Client(server.mcp, mode=mode, elicitation_callback=form if answer else None) as ai:
        result = await ai.call_tool("ask_meaning", args)
    return result, seen


def body(result):
    """The JSON of the result. The note comes in its own text block."""
    data = json.loads(result.content[0].text)
    if len(result.content) > 1:
        assert "final_message_template" not in data and result.content[1].text.startswith("**YouMeant note**")
        data["final_message_template"] = result.content[1].text
    return data


async def reply(*args, **kwargs):
    result, _ = await ask(*args, **kwargs)
    assert not result.is_error, result.content[0].text
    return body(result)


def accept(*answers, more=""):
    return ElicitResult(action="accept", content={**{f"answer_{n}": a for n, a in enumerate(answers, 1)}, "more": more})


@pytest.mark.anyio
@pytest.mark.parametrize("mode", ["auto", "legacy"])  # new and old AI apps
@pytest.mark.parametrize("questions, answers, prompt", [
    ([MISTAKE], [GOOD_SITE], f"{START} {AVOID}"),
    ([MISTAKE, DECIDE], [GOOD_SITE, "Points for many signs"], f"{START} {AVOID} {POINTS}"),
])
async def test_one_form_gives_the_clear_prompt_and_the_note(questions, answers, prompt, mode):
    result, [form] = await ask(accept(*answers), questions, mode)
    fields = form.requested_schema["properties"]
    assert SAID in form.message
    assert [fields[f"answer_{n}"]["title"] for n in range(1, len(questions) + 1)] == [q["question"] for q in questions]
    assert fields["answer_1"]["enum"] == [GOOD_SITE, OLD_SITE, server.NOT_SURE, server.NONE]
    answer = body(result)
    assert (answer["status"], answer["prompt"]) == ("ready", prompt)
    assert len(result.content) == 2
    box = "\n".join(["```text", START, AVOID, *([POINTS] if len(questions) == 2 else []), "```"])
    assert answer["final_message_template"] == (
        f"**YouMeant note**\n\n**You wrote:** {SAID}\n\n**I understood:**\n\n{box}\n\n{ASSUMED}\n\n"
        f"**New word:** false positive. {MEANS}\n\n"
        f"**Next time, add:** {MISSING}\n\n**Done:** [your summary of the work]")
    for part in ("exactly as it is, with your text in place of the two [brackets]", "without a form and without wrong_before"):
        assert part in answer["instruction"]
    [saved] = server.load_entries()
    assert saved == {"date": saved["date"], "said": SAID, "words": [{"name": "false positive", "means": MEANS}]}
    assert server.my_words() == [{"word": "false positive", "means": MEANS}]


@pytest.mark.anyio
@pytest.mark.parametrize("said, text, name, means, sentence", [
    ("This email sounds weird, fix it.", "It sounds too stiff", "tone", "The feeling that the words give, such as friendly or cold.", "Make the tone warmer."),
    ("My customer sheet is a mess.", "The same customer is there twice", "duplicates", "Rows that repeat the same thing.", "Remove the duplicates."),
    ("My video is boring.", "It is too slow", "pacing", "How fast things happen.", "Make the pacing faster."),
])
async def test_a_word_from_any_field_works_and_its_meaning_is_in_the_note(said, text, name, means, sentence):
    question = {**MISTAKE, "answers": [{"text": text, "word": {"name": name, "means": means}, "sentence": sentence}, DECIDE["answers"][0]]}
    answer = await reply(accept(f"{text} ({name})"), [question], said=said, start="Change only this.")
    assert answer["prompt"] == f"Change only this. {sentence}"
    assert f"\n\n**New word:** {name}. {means}\n\n" in answer["final_message_template"]
    assert server.my_words() == [{"word": name, "means": means}]


@pytest.mark.anyio
async def test_longest_label_and_longest_meaning_are_accepted():
    label = f"{'x' * 38} (tone)"
    assert len(label) == server.MAX_LABEL == 45
    note = (await reply(accept(label), with_word("tone", "m" * 120, 38)))["final_message_template"]
    assert f"**New word:** tone. {'m' * 120}\n" in note


def test_start_rule_is_short_and_has_its_limits():
    text = server.mcp.instructions
    assert len(text) <= 1500  # some AI apps cut off longer texts
    assert text.splitlines()[0].startswith("Call check_request before")  # Codex first shows only this line
    for part in ("call check_request one time", "also if you feel sure", "Do not call it for a fact", "wants no questions",
                 "answers your question or picks your option", "once for one request", "do the check again"):
        assert part in text


@pytest.mark.parametrize("others, small_edit, result", [
    (10, False, "ask"), (2, False, "ask"), (1, False, "work"), (0, False, "work"), (10, True, "work"), (0, True, "work")])
@pytest.mark.parametrize("surprise", ["Some websites stay blank.", "Einige Seiten bleiben leer.", "none"])  # the language does not matter
def test_check_asks_only_for_a_real_doubt_that_is_not_a_small_edit(surprise, others, small_edit, result):
    assert server.check_request("A page with previews.", surprise, others, small_edit)["next"] == result
    assert not server.TASTE.exists()  # the check saves nothing


@pytest.mark.parametrize("similar, others, small_edit, result, place, surprise", [
    ("your lead search", 0, False, "ask", True, False), ("your lead search", 5, False, "ask", True, True),
    ("", 5, False, "ask", False, True), (" None ", 0, False, "work", False, False), ("your lead search", 5, True, "work", False, False)])
def test_check_asks_where_a_new_thing_belongs(similar, others, small_edit, result, place, surprise):
    checked = server.check_request("A script that reads websites.", "They wanted a button.", others, small_edit, similar)
    assert checked["next"] == result
    assert ("what they have (your lead search), or make a separate one?" in checked["instruction"]) == place
    assert ("about the surprise" in checked["instruction"]) == surprise


def test_get_words_gives_the_steps_and_the_last_20_entries():
    entries = [{"date": "2026-12-25", "said": str(n), "words": [{"name": "tone", "means": "The feeling."}]} for n in range(21)]
    server.save_entries([*entries, {"date": "2026-12-25", "said": "no word", "words": []}, {"date": "2026-10-01", "said": "old", "picked": None}])
    result = server.get_words()
    assert set(result) == {"steps", "earlier"} and result["steps"] and result["earlier"] == entries[1:]


def test_word_is_in_the_answer_only_once():
    for text in (GOOD_SITE, GOOD_SITE.replace("(false", "(False")):
        assert server.Answer(**{**ANSWERS[0], "text": text}).label == GOOD_SITE


@pytest.mark.anyio
async def test_long_first_prompt_is_short_in_the_form_and_complete_in_the_saved_data():
    _, [form] = await ask(accept(GOOD_SITE, "Points for many signs"), said="make it better " * 50)
    assert form.message.startswith("YouMeant asks. You wrote: ") and len(form.message) < 90 and server.load_entries()[0]["said"] == "make it better " * 50
    _, [form] = await ask(accept(GOOD_SITE, "Points for many signs"), said="这封邮件听起来很奇怪" * 10)  # no spaces
    assert "这封邮件" in form.message and len(form.message) < 90


@pytest.mark.anyio
async def test_start_instruction_keeps_the_user_safe():
    text = (await reply(accept(GOOD_SITE, "Points for many signs")))["instruction"]
    assert "ask first before you delete data, publish, send messages or spend money" in text
    assert "Your final message must be the next text block" in text  # without this, Codex left the note out
    assert "undo only the changes that you made for it" in text and "two options" not in text


@pytest.mark.anyio
@pytest.mark.parametrize("damage", ["", "[{"])
async def test_damaged_file_gives_an_error_before_the_form_and_stays(damage):
    server.save_entries([])
    server.TASTE.write_text(damage, encoding="utf-8")
    result, seen = await ask(accept(GOOD_SITE, "Points for many signs"))
    assert result.is_error and "damaged" in result.content[0].text and seen == []
    assert server.TASTE.read_text(encoding="utf-8") == damage


@pytest.mark.anyio
async def test_a_part_that_the_user_does_not_know_asks_for_two_options():
    answer = await reply(accept(GOOD_SITE, server.NOT_SURE))
    assert answer["prompt"] == f"{START} {AVOID} I am not sure about how to decide. Give me two options before you change it."
    assert "Do the clear part first" in answer["instruction"]


@pytest.mark.anyio
async def test_own_words_are_in_the_prompt_without_changes():
    more = "only the BIG shops, plz\nnot the small ones"
    assert (await reply(accept(GOOD_SITE, server.NONE, more=more)))["prompt"] == f"{START} {AVOID} I also want to say: {more}"
    answer = await reply(accept(server.NONE, server.NONE, more=more))
    assert answer["prompt"] == f"{START} I also want to say: {more}" and "New word" not in answer["final_message_template"]
    assert [len(e["words"]) for e in server.load_entries()] == [1, 0]


@pytest.mark.anyio
@pytest.mark.parametrize("answer, status, text", [
    (accept(server.NOT_SURE, server.NOT_SURE), "not_sure", "easier questions"),
    (accept(server.NONE, server.NONE), "none", "What did you want to get, and what did you get?"),
    (accept(server.NONE, "One clear sign"), "none", "What did you want to get, and what did you get?"),
    (accept(server.NONE, server.NOT_SURE), "none", "What did you want to get, and what did you get?"),
    (ElicitResult(action="decline"), "closed", "wait for the answers"),
    (ElicitResult(action="cancel"), "closed", "wait for the answers"),
    (None, "ask_in_chat", "wait for the answers"),
])
async def test_no_useful_answer_never_starts_a_change(answer, status, text):
    result = await reply(answer)
    assert result["status"] == status and text in result["instruction"] and "Change nothing" in result["instruction"]
    assert "chat_answers" in result["instruction"]  # the AI knows what to do with an answer in the chat
    assert "prompt" not in result and "final_message_template" not in result and server.load_entries() == []


@pytest.mark.anyio
async def test_closed_form_gives_the_questions_for_the_chat():
    # Codex with full access declines the form before the user sees it.
    closed = await reply(ElicitResult(action="decline"))
    assert closed["questions"] == (await reply(None))["questions"] and "do not say that the user closed it" in closed["instruction"]


@pytest.mark.anyio
async def test_each_length_limit_is_in_the_description():
    def limits(node):
        if isinstance(node, dict):
            if "maxLength" in node:
                yield node["maxLength"], node["description"]
            node = list(node.values())
        if isinstance(node, list):
            for part in node:
                yield from limits(part)

    async with Client(server.mcp) as ai:
        found = [limit for t in (await ai.list_tools()).tools for limit in limits(t.input_schema)]
    assert len(found) == 7
    for limit, text in found:
        said = re.search(r"(\d+) characters or fewer", text)
        assert said and int(said[1]) <= limit, text


@pytest.mark.anyio
@pytest.mark.parametrize("entry", [
    {"words": [{"name": "False Positive", "means": MEANS}]},
    {"field": "web", "words": ["FALSE positive"]},  # versions 0.4 and 0.5
    {"field": "web", "passed": [], "picked": "False positive"},  # versions 0.2 and 0.3
])
async def test_learned_word_is_not_new_again_also_with_other_capital_letters(entry):
    server.save_entries([{"date": "2026-12-24", "said": "old", **entry}])
    assert "New word" not in (await reply(accept(GOOD_SITE, "One clear sign")))["final_message_template"]
    assert "**New word:** false negative." in (await reply(accept(OLD_SITE, "One clear sign")))["final_message_template"]
    assert [w["word"].lower() for w in server.my_words()] == ["false positive", "false negative"]


@pytest.mark.anyio
async def test_two_new_words_are_in_one_note():
    scoring = {"text": "Points", "word": {"name": "scoring", "means": "The total decides."}, "sentence": "Use scoring."}
    second = {**DECIDE, "answers": [scoring, DECIDE["answers"][1]]}
    note = (await reply(accept(GOOD_SITE, "Points (scoring)"), [MISTAKE, second]))["final_message_template"]
    assert f"\n\n**New words:** false positive. {MEANS} · scoring. The total decides.\n\n" in note


@pytest.mark.anyio
async def test_a_note_without_a_new_word_still_has_the_assumption_line():
    await reply(accept(GOOD_SITE), [MISTAKE])
    note = (await reply(accept(GOOD_SITE), [MISTAKE]))["final_message_template"]
    assert f"{AVOID}\n```\n\n{ASSUMED}\n\n**Next time, add:**" in note


@pytest.mark.anyio
@pytest.mark.parametrize("length, shown", [(200, "x" * 200), (201, "x" * 197 + "...")])
async def test_a_long_request_is_cut_in_the_note(length, shown):
    note = (await reply(accept(GOOD_SITE), [MISTAKE], said="x" * length))["final_message_template"]
    assert f"**You wrote:** {shown}\n\n" in note


@pytest.mark.anyio
async def test_backticks_in_the_prompt_do_not_close_the_box():
    answer = await reply(accept(GOOD_SITE, more="keep ``` as it is"), [MISTAKE])
    more = "I also want to say: keep ``` as it is"
    assert f"````text\n{START}\n{AVOID}\n{more}\n````\n\n" in answer["final_message_template"]
    assert answer["prompt"] == f"{START} {AVOID} {more}"


@pytest.mark.anyio
async def test_the_same_word_in_two_answers_is_one_new_word():
    second = {**DECIDE, "answers": [{**ANSWERS[0], "text": "Careful", "word": {"name": "False Positive", "means": MEANS}}, DECIDE["answers"][1]]}
    note = (await reply(accept(GOOD_SITE, "Careful (False Positive)"), [MISTAKE, second]))["final_message_template"]
    assert f"**new word:** false positive. {MEANS}\n\n".lower() in note.lower() and len(server.my_words()) == 1


@pytest.mark.anyio
@pytest.mark.parametrize("with_form", [True, False])
async def test_chat_answers_give_the_same_result_as_the_form(with_form):
    form = await reply(accept(GOOD_SITE, server.NOT_SURE, more="big shops"))
    server.save_entries([])
    asked = await reply(None)
    assert asked["questions"].startswith(f"**YouMeant asks:**\n1. {MISTAKE['question']}\n   a) {GOOD_SITE}\n") and asked["questions"].endswith(f"   d) {server.NONE}")
    result, seen = await ask(accept(OLD_SITE, "One clear sign") if with_form else None,
                             chat_answers={"picked": [GOOD_SITE, server.NOT_SURE], "more": "big shops"})
    assert body(result) == form and seen == []  # no second question


@pytest.mark.anyio
async def test_wrong_note_is_forgotten_and_older_entries_stay():
    def saved():
        return [(e["said"], [w["name"] for w in e["words"]]) for e in server.load_entries()]

    # The older entry has the same prompt, because short prompts such as "make it better" come back.
    await ask(accept(GOOD_SITE, "Points for many signs"))
    await ask(accept(GOOD_SITE, "Points for many signs"))
    asked = await reply(None, wrong_before=True)  # the answers come in the next call
    assert "Keep wrong_before" in asked["instruction"] and saved() == [(SAID, ["false positive"])] * 2
    await ask(None, wrong_before=True, chat_answers={"picked": [OLD_SITE, "Points for many signs"]})
    assert saved() == [(SAID, ["false positive"]), (SAID, []), (SAID, ["false negative"])]
    for _ in range(2):  # a repeated call does not reach an older entry
        await ask(accept(server.NOT_SURE, server.NOT_SURE), wrong_before=True)
        assert saved() == [(SAID, ["false positive"]), (SAID, []), (SAID, [])]
    await ask(accept(OLD_SITE, "One clear sign"))
    await ask(accept(server.NONE, server.NONE, more="be fair"))  # a wrong note without a word
    await ask(ElicitResult(action="decline"), wrong_before=True)
    assert [w["word"] for w in server.my_words()] == ["false positive", "false negative"]


@pytest.mark.anyio
@pytest.mark.parametrize("changes, text", [
    ({"questions": []}, "1 or 2 questions"),
    ({"questions": [MISTAKE, DECIDE, DECIDE]}, "1 or 2 questions"),
    ({"questions": [{**MISTAKE, "answers": ANSWERS[:1]}]}, "2 or 3 different answers"),
    ({"questions": [{**MISTAKE, "answers": ANSWERS[:1] * 2}]}, "2 or 3 different answers"),
    ({"questions": [DECIDE]}, "needs an expert word"),
    ({"questions": with_word("tone", "The feeling.", 39)}, "Too long"),  # 46 characters
    ({"questions": with_word("tone", "m" * 121)}, "120"),
    ({"questions": with_word("tone", " ")}, "means"),
    ({"questions": with_word(" ", "The feeling.")}, "name"),
    ({"questions": with_answer(word={"name": "false negative"})}, "means"),
    ({"questions": with_answer(sentence="Find every old site.")}, "Missing: false negative"),
    ({"questions": with_answer(text=" ")}, "text"),
    ({"questions": with_answer(sentence=" ")}, "sentence"),
    ({"questions": with_answer(sentence="false negative" + "x" * 287)}, "300"),
    ({"questions": [{**MISTAKE, "question": "x" * 61}]}, "60"),
    ({"start": " "}, "cannot be empty"),
    ({"said": " "}, "cannot be empty"),
    ({"missing": " "}, "cannot be empty"),
    ({"start": "x" * 301}, "300"),
    ({"missing": "x" * 121}, "120"),
    ({"chat_answers": {"picked": [GOOD_SITE]}}, "one answer in chat_answers for each"),
    ({"chat_answers": {"picked": ["the site", "Points for many signs"]}}, "'the site' is not an answer"),
])
async def test_wrong_input_gets_a_clear_error_and_the_user_sees_no_form(changes, text):
    result, seen = await ask(accept(GOOD_SITE, "Points for many signs"), **changes)
    assert result.is_error and text in result.content[0].text and seen == [] and server.load_entries() == []


@pytest.mark.parametrize("text, word, found", [
    ("Add an Error\nstate", "error state", True),
    ("Add margins", "margin", True),
    ("Write it in C++ first", "C++", True),
    ("Remove each duplicate row", "duplicates", True),
    ("Add one summary per month", "summaries", True),
    ("Use clear calls to action", "call to action", True),
    ("Follow up after two days", "follow-up", True),
    ("把邮件的语气改得更温暖。", "语气", True),
    ("把邮件的语气改得更温暖。", "结构", False),
    ("a household item", "hold", False),
    ("Make it shorter", "tone", False),
])
def test_mentions_finds_the_word_in_any_form_and_language(text, word, found):
    assert server.mentions(text, word) is found


def test_my_words_has_no_repeats_and_old_words_have_no_meaning():
    old = {"date": "2026-12-24", "field": "web", "passed": [], "said": "messy"}
    server.save_entries([*({**old, "picked": p} for p in ("padding", None, "current version")),
                         {"date": "2026-12-25", "field": "web", "said": "messy", "words": ["layout", "Padding"]},
                         {"date": "2026-12-26", "said": "stiff", "words": [{"name": "tone", "means": "The feeling."}, {"name": "Layout", "means": "The order."}]}])
    assert [{**w, "word": w["word"].lower()} for w in server.my_words()] == [
        {"word": "padding"}, {"word": "layout", "means": "The order."}, {"word": "tone", "means": "The feeling."}]


@pytest.mark.anyio
async def test_works_over_mcp_like_a_real_ai_app(tmp_path):
    alone = shutil.copy(server.__file__, tmp_path)  # there is no folder words/ next to it
    params = StdioServerParameters(command=sys.executable, args=[str(alone)], env={"YOUMEANT_HOME": str(tmp_path)})
    async with Client(params) as ai:
        listed = (await ai.list_tools()).tools
        assert [t.name for t in listed if (t.meta or {}).get("anthropic/alwaysLoad")] == ["check_request"]
        tools = {t.name: set(t.input_schema["properties"]) for t in listed}
        assert tools == {"check_request": {"my_result", "surprise", "others", "small_edit", "similar"}, "get_words": set(), "my_words": set(), "ask_meaning": {
            "said", "start", "questions", "missing", "chat_answers", "wrong_before"}}
        args = {"said": SAID, "start": START, "questions": [MISTAKE], "missing": MISSING}
        asked = json.loads((await ai.call_tool("ask_meaning", args)).content[0].text)
        assert asked["status"] == "ask_in_chat"
        ready = json.loads((await ai.call_tool("ask_meaning", {**args, "chat_answers": {"picked": [GOOD_SITE]}})).content[0].text)
        assert ready["prompt"] == f"{START} {AVOID}"
    assert json.loads((tmp_path / "taste.json").read_text(encoding="utf-8"))[0]["words"] == [{"name": "false positive", "means": MEANS}]
