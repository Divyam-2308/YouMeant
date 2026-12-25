"""YouMeant: turn a vague prompt into a clear one, and learn the expert words.

Install: pip install "mcp>=2"
Run:     python server.py   (an AI app starts this for you, over MCP stdio)
"""
import json
import os
import re
import textwrap
import threading
from datetime import date
from pathlib import Path
from typing import Annotated, Literal

from mcp.server import MCPServer
from mcp.server.mcpserver import AcceptedElicitation, Context, Elicit, ElicitationResult, Resolve
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import BaseModel, Field, create_model

HERE = Path(__file__).parent
TASTE = Path(os.environ.get("YOUMEANT_HOME", Path.home() / ".youmeant")) / "taste.json"
PACKS = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted((HERE / "words").glob("*.json"))}

NOT_SURE = "I am not sure"
NONE = "None of these"
MAX_LABEL = 45  # longer answers are cut off in the form of the Claude app

STEPS = f"""How to help this user. They do not know expert words, so never ask them to use one.
Your job is to make their prompt clear, not to improve the design. Change nothing in the work before ask_meaning returns 'ready'.
If their request already names the place and the exact change, or they want no questions, do not ask: do the work.
1. Look at the real work first. Do not ask about things that you can see there.
2. Call ask_meaning with 1 or 2 short questions in plain words. Put the most likely answer first.
   Use 'earlier' for better answers: it shows which expert words the user's own words led to before.
   A result feels wrong: the first question finds the problem, and its answers name the place.
   One answer must be about using the page, such as a wrong order or something missing.
   New work: ask what people must be able to do there, or what happens when something goes wrong.
   Ask a second question only if its answer changes the work, for example what must stay the same.
   Keep each answer very short. YouMeant adds the word in parentheses, and text and word together must have {MAX_LABEL - 3} characters or fewer.
3. Follow the instruction that ask_meaning returns. Write your final message with its final_message_template.
   The user learns the expert word from it.
The user sees two forms or fewer for one request. Never answer a question for the user."""


class Answer(BaseModel):
    text: str = Field(min_length=1, description=(
        f"One possible answer in 3 to 6 plain words. Do not put the expert word in it: it is added for you in parentheses. "
        f"Text and word together: {MAX_LABEL - 3} characters or fewer. Example: 'Text is too close to the card edge'"))
    word: str | None = Field(None, description="The word from the pack for this answer, if there is one")
    sentence: str = Field(min_length=1, max_length=300, description=(
        "The complete sentence for the clear prompt if the user picks this answer. It names the place, contains the expert word, "
        "and says in plain words what the user will see. "
        "Example: 'Add more padding inside the lead cards, so the text does not touch the edges.'"))

    @property
    def label(self) -> str:
        # Some AIs already put the word at the end of the text.
        return f"{self.text.removesuffix(f'({self.word})').strip()} ({self.word})" if self.word else self.text


class Question(BaseModel):
    question: str = Field(min_length=1, max_length=60, description="A short question in plain words. Example: 'What is wrong with the leads page?'")
    topic: str = Field(min_length=1, max_length=80, description=(
        "What the question is about. It must fit after 'I am not sure about'. Example: 'the space in the lead cards'"))
    answers: list[Answer] = Field(description=f"2 or 3 answers. '{NOT_SURE}' and '{NONE}' are added for you.")

    @property
    def labels(self) -> list[str]:
        return [*(a.label for a in self.answers), NOT_SURE, NONE]


class ChatAnswers(BaseModel):
    picked: list[str] = Field(description=(
        f"The user's answer to each question, in order. Copy the answer text with its word in parentheses, or '{NOT_SURE}' or '{NONE}'."))
    more: str = Field("", max_length=2000, description="What the user added in their own words")


LOCK = threading.Lock()


def mentions(text: str, word: str) -> bool:
    """True if the text has the word, also as a plural or across two lines."""
    return re.search(rf"\b{re.escape(word)}s?\b", " ".join(text.split()), re.IGNORECASE) is not None


def pack(field: str) -> list[dict]:
    if field not in PACKS:
        raise ToolError(f"No word pack for '{field}'. Available: {', '.join(PACKS)}")
    return PACKS[field]


def check_words(field: str, names: list[str]) -> None:
    known = {w["word"] for w in pack(field)}
    if unknown := [n for n in names if n not in known]:
        raise ToolError(f"Not in the '{field}' pack: {', '.join(unknown)}. Use: {', '.join(sorted(known))}")


def load_entries() -> list[dict]:
    return json.loads(TASTE.read_text(encoding="utf-8")) if TASTE.exists() else []


def save_entries(entries: list[dict]) -> None:
    TASTE.parent.mkdir(parents=True, exist_ok=True)
    # Write to a second file first, so a crash cannot destroy the saved words.
    part = TASTE.with_suffix(".part")
    part.write_text(json.dumps(entries, indent=2), encoding="utf-8")
    part.replace(TASTE)


def forget_wrong(field: str, said: str) -> None:
    """Remove the newest entry if it is from the wrong meaning. Answers without a picked meaning save nothing."""
    entries = load_entries()
    if entries and (entries[-1]["field"], entries[-1]["said"]) == (field, said):
        save_entries(entries[:-1])


def learned() -> list[tuple[str, str]]:
    """The field and name of each saved word, without repeats."""
    # Entries from versions 0.2 and 0.3 have one word in "picked".
    return list(dict.fromkeys((e["field"], w) for e in load_entries() for w in e.get("words", [e.get("picked")])))


mcp = MCPServer("youmeant", instructions=(
    "Use youmeant to turn a vague prompt into a clear one before you do the work. Use it by yourself, without being asked, in two cases. "
    "1. The user feels that a result is wrong but does not name the problem, for example 'it looks messy', 'boring', 'fix this page' or 'make it better'. "
    "2. The user asks for new work without the important details, for example 'build me a sign-in page'. "
    "Do not use it if the request already names the place and the exact change, or if the user wants no questions. "
    "Start with get_words, and change nothing before the user answers. "
    "Write your final message with the final_message_template that ask_meaning returns."))


@mcp.tool()
def get_words(field: str) -> dict:
    """Start here when the user's request for a web page or a video is vague.
    Returns the steps to follow, the expert words of the field, and what the user's own words meant earlier.
    field: 'web' or 'video'."""
    words = pack(field)
    return {"steps": STEPS, "words": words, "earlier": [e for e in load_entries() if e["field"] == field][-20:]}


def ask_user(field: str, said: str, start: str, questions: list[Question], missing: str,
             chat_answers: ChatAnswers | None, ctx: Context) -> Elicit[BaseModel] | None:
    """Check everything and build the form. Return None if there is no form to show."""
    answers = [a for q in questions for a in q.answers]
    words = [a.word for a in answers if a.word]
    check_words(field, words)
    if not 1 <= len(questions) <= 2:
        raise ToolError("Give 1 or 2 questions.")
    if any(not 2 <= len(q.answers) <= 3 or len(set(q.labels)) != len(q.labels) for q in questions):
        raise ToolError("Give each question 2 or 3 different answers.")
    if not words:
        raise ToolError("At least one answer needs a word from the pack, so the user can learn it.")
    if long := [f"'{a.label}' ({len(a.label)})" for a in answers if len(a.label) > MAX_LABEL]:
        raise ToolError(f"Use {MAX_LABEL} characters or fewer for an answer with its word. Too long: {', '.join(long)}")
    if unused := [a.word for a in answers if a.word and not mentions(a.sentence, a.word)]:
        raise ToolError(f"The sentence of an answer must contain its word. Missing: {', '.join(unused)}")
    if not said.strip() or not start.strip() or not missing.strip():
        raise ToolError("said, start and missing cannot be empty.")
    if chat_answers:
        if len(chat_answers.picked) != len(questions):
            raise ToolError("Give one answer in chat_answers for each question.")
        for q, p in zip(questions, chat_answers.picked):
            if p not in q.labels:
                raise ToolError(f"'{p}' is not an answer to '{q.question}'. Use one of: {'; '.join(q.labels)}")
        return None
    forms = ctx.client_capabilities and ctx.client_capabilities.elicitation
    if not forms or (forms.url and not forms.form):
        return None
    form = create_model(
        "Meaning",
        **{f"answer_{n}": (Literal[tuple(q.labels)], Field(title=q.question)) for n, q in enumerate(questions, 1)},
        more=(str, Field("", title="Anything to add? (optional)", max_length=2000)))
    return Elicit(f'You wrote: "{textwrap.shorten(said, 60, placeholder="...")}"', form)


@mcp.tool()
def ask_meaning(
        field: str,
        said: Annotated[str, Field(description="The user's first prompt, exactly as they wrote it")],
        start: Annotated[str, Field(max_length=300, description=(
            "The first sentence of the clear prompt. Only things that the user said or that you saw in the work. "
            "Example: 'Change only this on the leads page.' or 'Build a sign-in page with an email field and a password field.'"))],
        questions: list[Question],
        missing: Annotated[str, Field(max_length=120, description=(
            "What the first prompt lacked, to fit after 'Next time, add:'. Describe the prompt and do not judge the user. "
            "Example: 'the place and the exact problem.'"))],
        answer: Annotated[ElicitationResult[BaseModel], Resolve(ask_user)],
        chat_answers: Annotated[ChatAnswers | None, Field(description=(
            "Only for answers that the user really gave in the chat. Never fill this in with your own guess."))] = None,
        wrong_before: Annotated[bool, Field(description="True only in the first call after the user said that you understood them wrong")] = False) -> dict:
    """Ask the user 1 or 2 short questions to find what they mean, before you change anything.
    Returns the clear prompt and a template for your final message, or what to do next."""
    with LOCK:
        asks_in_chat = not chat_answers and isinstance(answer, AcceptedElicitation) and answer.data is None
        if wrong_before and not asks_in_chat:  # the same call comes again with chat_answers
            forget_wrong(field, said)
        if chat_answers:
            picked, more = chat_answers.picked, chat_answers.more.strip()
        elif not isinstance(answer, AcceptedElicitation):
            return {"status": "closed", "instruction": (
                "The user closed the questions. Change nothing. Ask in the chat what they want. "
                "If you list problems, keep each expert word in parentheses, so the user learns it. "
                "If they pick one of your answers there, call ask_meaning with chat_answers.")}
        elif asks_in_chat:
            lines = [line for n, q in enumerate(questions, 1)
                     for line in (f"{n}. {q.question}", *(f"   {letter}) {label}" for letter, label in zip("abcde", q.labels)))]
            return {"status": "ask_in_chat", "questions": "\n".join(lines), "instruction": (
                "Change nothing. Show these questions to the user and wait for the answers. "
                "Then call ask_meaning again with the same questions and the user's answers in chat_answers.")}
        else:
            picked = [getattr(answer.data, f"answer_{n}") for n in range(1, len(questions) + 1)]
            more = answer.data.more.strip()

        if not more and set(picked) == {NOT_SURE}:
            return {"status": "not_sure", "instruction": (
                "Change nothing. Call ask_meaning one more time with easier questions, and give an example in each answer. "
                "If this was already the easier form, do not ask again: show two options in the chat and wait.")}
        if not more and set(picked) <= {NOT_SURE, NONE}:
            return {"status": "none", "instruction": (
                "Change nothing. Ask one plain question in the chat: 'What did you try to do when it felt wrong?' "
                "For new work, ask: 'What must people be able to do there?'")}

        chosen = [a for q, p in zip(questions, picked) for a in q.answers if a.label == p]
        unsure = [q.topic for q, p in zip(questions, picked) if p == NOT_SURE]
        prompt = " ".join([
            start.strip(),
            *(a.sentence.strip() for a in chosen),
            *(f"I am not sure about {topic}. Give me two options before you change it." for topic in unsure),
            *([f"I also want to say: {more}"] if more else [])])

        known = {name for f, name in learned() if f == field}
        words = list(dict.fromkeys(a.word for a in chosen if a.word))
        new = [f"{w['word']}. {w['means']}" for name in words if name not in known for w in PACKS[field] if w["word"] == name]
        note = [f"**I understood:** {prompt}"]
        if new:
            note.append(f"**New word{'s' if len(new) > 1 else ''}:** {' · '.join(new)}")
        note.append(f"**Next time, add:** {missing.strip()}")

        if chosen:
            save_entries([*load_entries(), {"date": date.today().isoformat(), "field": field, "said": said, "words": words}])
    # A template for the final message is the only form that AIs follow. They skip a note that they must write before the work.
    template = "\n\n".join([*note, "**Done:** [your summary of the work]"])
    return {"status": "ready", "prompt": prompt, "final_message_template": template, "instruction": (
        "Start the work now, without another question. Do what the prompt says and nothing more: "
        "if you see other problems, name them in your summary and do not change them. "
        + ("Do the clear part first. Then show two options for what the user is not sure about, and wait. " if unsure else "")
        + "Still ask first before you delete data, publish, send messages or spend money. "
        "If the user says that you understood it wrong, undo only the changes that you made for it, "
        "and call ask_meaning with the same said, new questions and wrong_before.")}


@mcp.tool()
def my_words() -> list[dict]:
    """List every expert word that the user has learned, with its meaning and the sentence to tell an AI."""
    return [{"field": f, **w} for f, name in learned() for w in PACKS.get(f, []) if w["word"] == name]


if __name__ == "__main__":
    mcp.run()
