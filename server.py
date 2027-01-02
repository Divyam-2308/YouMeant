"""YouMeant: turn a vague prompt into a clear one, and learn the expert words.

Install: pip install "mcp>=2"
Run:     python server.py   (an AI app starts this for you, over MCP stdio)
"""
import json
import os
import re
import threading
from datetime import date
from pathlib import Path
from typing import Annotated, Literal

from mcp.server import MCPServer
from mcp.server.mcpserver import AcceptedElicitation, Context, Elicit, ElicitationResult, Resolve
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import CallToolResult, TextContent, ToolAnnotations
from pydantic import BaseModel, ConfigDict, Field, create_model

TASTE = Path(os.environ.get("YOUMEANT_HOME", Path.home() / ".youmeant")) / "taste.json"

NOT_SURE = "I am not sure"
NONE = "None of these"
ASKS = "**YouMeant asks:**"  # AI apps also ask their own questions, so the user must see which ones are from YouMeant
MAX_LABEL = 45  # longer answers are cut off in the form of the Claude app

STEPS = f"""How to help this user. They do not know the expert words of the field, so never ask them to use one.
Your job is to make their prompt clear, not to improve other things. Change nothing in the work before ask_meaning returns 'ready'.
If only one result fits their words after you look, or they want no questions, do not ask: do the work.
1. Read the whole chat and look at the real work first. Do not ask about things that you can see there.
   The chat shows what words such as 'this', short forms and earlier decisions mean. Do not ask that again.
   Each question and answer must be about the work that this chat is on now.
2. Call ask_meaning with 1 or 2 short questions in plain words. Put the most likely answer first.
   Use 'earlier' for better answers: it shows which expert words the user's own words led to before.
   Use it only if it was the same kind of work. If one of its words fits, write it exactly the same.
   The first question finds the problem, or what the result must do.
   Ask a second question only if its answer changes the work, for example what must stay the same, who the result is for, or which mistake is worse.
   If check_request returned 'ask', ask the questions that it named.
   Each answer is one result that the user can picture, not only a technique. If it has a clear disadvantage, say so. Do not repeat a result that the user refused.
   Make the answers different in kind, not versions of one idea. For an email: it sounds too stiff, the next step is not clear, the main point comes too late.
   Give an answer its expert word if there is one. At least one answer needs one.
   It is a term that people in the field really use, and the most common one. Never invent a word, and never use the name of a product, a file or a function.
   Keep each answer very short. YouMeant adds the word in parentheses, and text and word together must have {MAX_LABEL - 3} characters or fewer.
3. Follow the instruction that ask_meaning returns. Write your final message with its final_message_template.
   The user learns the expert word from it.
The user sees two forms or fewer for one request. A form after wrong_before does not count. Never answer a question for the user."""


# Some AI apps, such as Codex, do not show max_length to the AI. So each description says a limit, a little lower than the real one.
class Word(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, description=(
        "A term that people in the field really use, not a name that you invent. Examples: 'false positive', 'call to action', 'pivot table'"))
    means: str = Field(min_length=1, max_length=120, description=(
        "One complete sentence in plain words, without other expert words. 100 characters or fewer. Example: 'The check says yes, but the true answer is no.'"))


class Answer(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    text: str = Field(min_length=1, description=(
        f"One possible answer in 3 to 6 plain words. Do not put the expert word in it: it is added for you in parentheses. "
        f"Text and word together: {MAX_LABEL - 3} characters or fewer. Example: 'The same customer is there twice'"))
    word: Word | None = Field(None, description="The expert word for this answer, if there is one")
    sentence: str = Field(min_length=1, max_length=300, description=(
        "The complete sentence for the clear prompt if the user picks this answer. It says what to do and where, contains the expert word, "
        "and says in plain words what the user will get. 250 characters or fewer. "
        "Example: 'Remove the duplicates from the customer sheet, so each customer is there only once.'"))

    @property
    def label(self) -> str:
        # Some AIs already put the word at the end of the text.
        if not self.word:
            return self.text
        text = re.sub(rf"\s*\({re.escape(self.word.name)}\)$", "", self.text, flags=re.IGNORECASE)
        return f"{text} ({self.word.name})"


class Question(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    question: str = Field(min_length=1, max_length=60, description="A short question in plain words. 50 characters or fewer. Example: 'What feels wrong in the email?'")
    topic: str = Field(min_length=1, max_length=80, description=(
        "What the question is about. It must fit after 'I am not sure about'. 60 characters or fewer. Example: 'how the app should decide'"))
    answers: list[Answer] = Field(description=f"2 or 3 answers. '{NOT_SURE}' and '{NONE}' are added for you.")

    @property
    def labels(self) -> list[str]:
        return [*(a.label for a in self.answers), NOT_SURE, NONE]


class ChatAnswers(BaseModel):
    picked: list[str] = Field(description=(
        f"The user's answer to each question, in order. Copy the answer text with its word in parentheses, or '{NOT_SURE}' or '{NONE}'."))
    more: str = Field("", max_length=2000, description="What the user added in their own words. 2000 characters or fewer.")


LOCK = threading.Lock()


def mentions(text: str, word: str) -> bool:
    """True if the text has the word, also in another form: 'duplicate' for 'duplicates', 'calls to action' for 'call to action'."""
    # A wrong yes does little harm. A wrong no stops the user. Languages such as Chinese have no space around a word.
    text = text.casefold()
    parts = re.findall(r"\w+", word.casefold())
    return all(re.search(r"(?<!\w)" + re.escape(p[:max(3, len(p) - 3)]) if p.isascii() else re.escape(p), text) for p in parts)


def load_entries() -> list[dict]:
    try:
        return json.loads(TASTE.read_text(encoding="utf-8-sig")) if TASTE.exists() else []
    except ValueError:
        raise ToolError(f"The file with the saved words is damaged. Ask the user to repair or rename it: {TASTE}") from None


def save_entries(entries: list[dict]) -> None:
    TASTE.parent.mkdir(parents=True, exist_ok=True)
    # Write to a second file first, so a crash cannot destroy the saved words.
    part = TASTE.with_suffix(".part")
    part.write_text(json.dumps(entries, indent=2), encoding="utf-8")
    part.replace(TASTE)


def forget_wrong(said: str) -> None:
    """Take the words out of the newest entry if it is from the wrong meaning. The empty entry stays,
    so a second call cannot reach an older entry of the same prompt."""
    entries = load_entries()
    if entries and entries[-1]["said"] == said:
        save_entries([*entries[:-1], {**entries[-1], "words": []}])


def learned() -> dict[str, dict]:
    """Each saved word in the order learned, without repeats. The keys ignore capital letters."""
    words = {}
    for e in load_entries():
        # Entries from versions 0.2 and 0.3 have one word in "picked". Words from before version 0.6 have no meaning.
        for w in e.get("words", [e.get("picked")]):
            if w in (None, "current version"):
                continue
            name, means = (w, None) if isinstance(w, str) else (w["name"], w["means"])
            word = words.setdefault(name.casefold(), {"word": name})
            if means:
                word.setdefault("means", means)
    return words


ANSWER_IN_CHAT = (" Then call ask_meaning again with the same questions and their answer in chat_answers. "
                  f"If it is not one of your answers, use '{NONE}' and put their own words in 'more'.")

READ_ONLY = ToolAnnotations(read_only_hint=True, destructive_hint=False, idempotent_hint=True, open_world_hint=False)

# Codex first shows the AI only the first line, so the start rule must be there.
mcp = MCPServer("youmeant", instructions="""Call check_request before you create or rewrite something, or give a plan or a recommendation, in any field: it finds out if you are about to guess what the user means.
Before you create or rewrite something, or give a plan or a recommendation, call check_request one time, after you read the chat and look at the real work. Call it for each new request, also in the middle of a chat, also if the request is long, detailed or in another language, and also if you feel sure: a wrong guess feels sure too.
If it returns 'ask', start youmeant. If it returns 'work', do the work and do not ask.
Do not call it for a fact, a bug that you can find, a routine step such as commit or test, or how or when to do the work.
Do not start it if the user wants no questions, answers your question or picks your option. Start it once for one request, and not again after the user closed the form. If the user says that the result is wrong, do the check again.
Ask with ask_meaning and not with questions of your own. Start with get_words, and change nothing before the user answers.
Write your final message with the final_message_template that ask_meaning returns.""")


# Claude Code hides a tool until the AI searches for it. In tests, the AI then skipped the check.
@mcp.tool(title="Check the request", annotations=READ_ONLY, meta={"anthropic/alwaysLoad": True})
def check_request(
        my_result: Annotated[str, Field(description="What the user gets if you follow your own reading. One concrete sentence.")],
        surprise: Annotated[str, Field(description=(
            "First read the request with the whole chat and the work. A meaning that they already show is not a surprise. "
            "Only a difference in what the user gets counts, not in how or when you work, such as now or in the background. "
            "Then imagine that the user sees my_result and says: 'That is not what I meant.' Write the most likely reason in one sentence. "
            "Look in this order. 1. The same words also mean a different result: test each word and number that decides the result. "
            "2. You decided something important for them. 3. Something will not work or will be missing, and they do not know it. "
            "Also count what you plan to tell them only at the end."))],
        others: Annotated[int, Field(ge=0, le=10, description=(
            "Ten careful people get the same words, files and whole chat, and cannot ask. How many of them make the other result from 'surprise'? A number from 0 to 10. "
            "Count honestly: that you find your reading more likely does not make it 0. It is 0 if the user, the chat or a file already names this point and decides it."))],
        small_edit: Annotated[bool, Field(description=(
            "This is about the size of your work, not about how easy a correction is. True only if the work changes one value in one place, such as one size, one name or one date. "
            "False if you write, rewrite, calculate, sort or build something, or if you give a plan or advice."))],
        similar: Annotated[str, Field(description=(
            "Only if my_result makes a new thing, such as a new tool, script, page, sheet or document: which thing do they already have that does a part of the same job, "
            "for example reads the same input or gives the same kind of result? Look in the work and in the chat, and name it in words that the user knows. "
            "Empty if there is none, if you only change a thing that they have, or if the user already said to add it there or to keep it separate."))] = "") -> dict:
    """Call this before you create or rewrite something, or give a plan or a recommendation. It finds out if you are about to guess."""
    if small_edit:
        return {"next": "work", "instruction": "Do the work now. Do not ask."}
    ask = []
    if similar.strip().casefold() not in ("", "none"):
        ask.append(f"One question is where the new thing belongs: add it to what they have ({similar.strip()}), or make a separate one? An answer names what they have.")
    if others >= 2:  # one of ten is normal noise
        ask.append("One question is about the surprise, and its answers are the results that the user can choose from.")
    if ask:
        return {"next": "ask", "instruction": " ".join(["You are about to guess. Call get_words and then ask_meaning.", *ask])}
    return {"next": "work", "instruction": "Do the work now. Do not ask."}


@mcp.tool(title="Get earlier words", annotations=READ_ONLY)
def get_words() -> dict:
    """Start here when a request fits two clearly different results, in any field.
    Returns the steps to follow, and what the user's own words meant earlier."""
    return {"steps": STEPS, "earlier": [e for e in load_entries() if e.get("words", e.get("picked"))][-20:]}


def ask_user(said: str, start: str, questions: list[Question], missing: str,
             chat_answers: ChatAnswers | None, ctx: Context) -> Elicit[BaseModel] | None:
    """Check everything and build the form. Return None if there is no form to show."""
    answers = [a for q in questions for a in q.answers]
    words = [a.word for a in answers if a.word]
    if not 1 <= len(questions) <= 2:
        raise ToolError("Give 1 or 2 questions.")
    if any(not 2 <= len(q.answers) <= 3 or len(set(q.labels)) != len(q.labels) for q in questions):
        raise ToolError("Give each question 2 or 3 different answers.")
    if not words:
        raise ToolError("At least one answer needs an expert word, so the user can learn it.")
    if long := [f"'{a.label}' ({len(a.label)})" for a in answers if len(a.label) > MAX_LABEL]:
        raise ToolError(f"Use {MAX_LABEL} characters or fewer for an answer with its word. Too long: {', '.join(long)}")
    if unused := [w.name for a in answers if (w := a.word) and not mentions(a.sentence, w.name)]:
        raise ToolError(f"The sentence of an answer must contain its word, in the same form as in 'name'. Missing: {', '.join(unused)}")
    load_entries()  # a damaged file must stop here, before the user answers the form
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
    said = " ".join(said.split())
    return Elicit(f'YouMeant asks. You wrote: "{said if len(said) <= 60 else said[:57] + "..."}"', form)


# Destructive: forget_wrong removes saved words. Not idempotent: each answered call saves a new entry.
@mcp.tool(title="Ask what you mean", structured_output=False, annotations=ToolAnnotations(
    read_only_hint=False, destructive_hint=True, idempotent_hint=False, open_world_hint=False))
def ask_meaning(
        said: Annotated[str, Field(description="The user's newest request, exactly as they wrote it")],
        start: Annotated[str, Field(max_length=300, description=(
            "The first sentence of the clear prompt. Only things that the user said in this chat or that you saw in the work. "
            "Name the thing that words such as 'this' point to. 250 characters or fewer. "
            "Example: 'Change only this in the email to the customer.' or 'Build the check that decides if a review is fake.'"))],
        questions: list[Question],
        missing: Annotated[str, Field(max_length=120, description=(
            "What the first prompt lacked, to fit after 'Next time, add:'. Describe the prompt and do not judge the user. 100 characters or fewer. "
            "Example: 'what feels wrong and how it should feel.'"))],
        answer: Annotated[ElicitationResult[BaseModel], Resolve(ask_user)],
        chat_answers: Annotated[ChatAnswers | None, Field(description=(
            "Only for answers that the user really gave in the chat. Never fill this in with your own guess."))] = None,
        wrong_before: Annotated[bool, Field(description="True in the call after the user said that you understood them wrong, and again when you send the chat_answers for it")] = False) -> dict:
    """Ask the user 1 or 2 short questions to find what they mean, before you change anything.
    Returns the clear prompt and a template for your final message, or what to do next."""
    with LOCK:
        asks_in_chat = not chat_answers and isinstance(answer, AcceptedElicitation) and answer.data is None
        if wrong_before and not asks_in_chat:  # the same call comes again with chat_answers
            forget_wrong(said)
        in_chat = f"{ASKS}\n" + "\n".join(line for n, q in enumerate(questions, 1)
                            for line in (f"{n}. {q.question}", *(f"   {letter}) {label}" for letter, label in zip("abcde", q.labels))))
        if chat_answers:
            picked, more = chat_answers.picked, chat_answers.more.strip()
        elif not isinstance(answer, AcceptedElicitation):
            # Codex with full access declines the form itself, and the answer looks the same as from a user.
            return {"status": "closed", "questions": in_chat, "instruction": (
                "The form closed without an answer. Some AI apps close it before the user sees it, so do not say that the user closed it. "
                "Change nothing. Show these questions in the chat exactly as they are, with the first line and all answers, and wait for the answers." + ANSWER_IN_CHAT)}
        elif asks_in_chat:
            return {"status": "ask_in_chat", "questions": in_chat, "instruction": (
                "Change nothing. Show these questions in the chat exactly as they are, with the first line and all answers, and wait for the answers. "
                "Then call ask_meaning again with the same questions and the user's answers in chat_answers. "
                "Keep wrong_before as it was in this call.")}
        else:
            picked = [getattr(answer.data, f"answer_{n}") for n in range(1, len(questions) + 1)]
            more = answer.data.more.strip()

        if not more and set(picked) == {NOT_SURE}:
            return {"status": "not_sure", "instruction": (
                "Change nothing. Call ask_meaning one more time with easier questions, and give an example in each answer. "
                "If this was already the easier form, do not ask again: show two options in the chat and wait." + ANSWER_IN_CHAT)}
        # Without an answer to the first question, the AI would have to guess the problem.
        if not more and (picked[0] == NONE or set(picked) <= {NOT_SURE, NONE}):
            return {"status": "none", "instruction": (
                f"Change nothing. Ask one plain question in the chat: '{ASKS} What did you want to get, and what did you get?'" + ANSWER_IN_CHAT)}

        chosen = [a for q, p in zip(questions, picked) for a in q.answers if a.label == p]
        unsure = [q.topic for q, p in zip(questions, picked) if p == NOT_SURE]
        parts = [
            start.strip(),
            *(a.sentence.strip() for a in chosen),
            *(f"I am not sure about {topic}. Give me two options before you change it." for topic in unsure),
            *([f"I also want to say: {more}"] if more else [])]
        prompt = " ".join(parts)

        known = learned()
        words = {a.word.name.casefold(): a.word for a in chosen if a.word}
        new = [f"{w.name}. {w.means}" for key, w in words.items() if key not in known]
        # The AI fills this after the work, so choices that it made during the work are in it too.
        wrote = " ".join(said.split())
        if len(wrote) > 200:
            wrote = wrote[:197] + "..."
        # A code block gets a copy button in most AI apps. The fence is longer than any backticks in the prompt.
        fence = "`" * max(3, 1 + max(map(len, re.findall("`+", prompt)), default=0))
        box = "\n".join([f"{fence}text", *parts, fence])
        note = ["**YouMeant note**", f"**You wrote:** {wrote}", f"**I understood:**\n\n{box}", "**I also assumed:** [each choice that changes the result and that the user did not say or see in the work: "
                "3 short sentences or fewer, in their language, or 'nothing']"]
        if new:
            note.append(f"**New word{'s' if len(new) > 1 else ''}:** {' · '.join(new)}")
        note.append(f"**Next time, add:** {missing.strip()}")

        # Also saved without words, so forget_wrong always finds the entry of this note.
        save_entries([*load_entries(), {"date": date.today().isoformat(), "said": said, "words": [w.model_dump() for w in words.values()]}])
    # A template for the final message is the only form that AIs follow. They skip a note that they must write before the work.
    template = "\n\n".join([*note, "**Done:** [your summary of the work]"])
    # Codex often leaves out a note that is escaped inside JSON, so the note has its own text block.
    result = {"status": "ready", "instruction": (
        "The user cannot see this result. The YouMeant note is a part of the answer that they asked for, and they need to read it. "
        "So copy it to the top of your final message, also after long work and also if that message is short. "
        "Your final message must be the next text block, exactly as it is, with your text in place of the two [brackets]. "
        "Start the work now, without another question. Do what the prompt says and nothing more: "
        "if you see other problems, name them in your summary and do not change them. "
        + ("Do the clear part first. Then show two options for what the user is not sure about, and wait. " if unsure else "")
        + "Still ask first before you delete data, publish, send messages or spend money. "
        "If the user corrects an assumption, change only that part, without a form and without wrong_before. "
        "If the user says that you understood it wrong, undo only the changes that you made for it, "
        "and call ask_meaning with the same said, new questions and wrong_before."), "prompt": prompt}
    return CallToolResult(content=[TextContent(type="text", text=json.dumps(result)), TextContent(type="text", text=template)])


@mcp.tool(title="List my words", annotations=READ_ONLY)
def my_words() -> list[dict]:
    """List every expert word that the user has learned, with its meaning. Words from old versions have no meaning."""
    return list(learned().values())


if __name__ == "__main__":
    mcp.run()
