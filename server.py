"""YouMeant: turn a vague prompt into a clear one, and learn the expert words.

Install: pip install "mcp>=2"
Run:     python server.py   (an AI app starts this for you, over MCP stdio)
"""
import json
import os
import re
import secrets
import threading
import webbrowser
from datetime import date
from functools import cache
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Annotated, Literal

from mcp.server import MCPServer
from mcp.server.mcpserver import AcceptedElicitation, Context, Elicit, ElicitationResult, Resolve
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import BaseModel, Field, create_model

HERE = Path(__file__).parent
TASTE = Path(os.environ.get("YOUMEANT_HOME", Path.home() / ".youmeant")) / "taste.json"
PACKS = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted((HERE / "words").glob("*.json"))}

STEPS = """How to help this user. They do not know expert words, so never ask them to use one.
Your job is to make their prompt clear, not to improve the design. Change nothing in the work before get_prompt says 'approved'.
If their request already names the place and the exact change, or they want no questions, do not ask: do the work.
1. Look at the real work first. Do not ask about things that you can see there.
2. Call ask_meaning with 1 to 3 short questions in plain words. Put the most likely answer first.
   Use 'earlier' for better answers: it shows which expert words the user's own words led to before.
   A result feels wrong: ask for the place, the problem and what must stay the same.
   One problem answer must be about using the page, such as a wrong order or something missing.
   New work: ask what people must be able to do there, and what happens when something goes wrong.
3. Follow the instruction that ask_meaning returns. Then write the better prompt, as the user would say it to an AI:
   - the place, the exact change in expert words, and what must stay the same
   - after each expert word, plain words that say what the user will see
   - only things that the user said or chose, or that you saw in the work
   - a line that starts with 'I assume' for each thing that you had to assume
   - 1,000 characters or fewer
4. Call show_prompt. Ask the user to read the prompt in the browser. If it did not open, give them the link.
5. Call get_prompt. If it says 'waiting', call it again, or ask the user to tell you when they are done.
6. Follow the returned instruction."""

NOT_SURE = "I am not sure"
NONE = "None of these"
MAX_BETTER = 1000
MAX_EDITED = 4000


class Answer(BaseModel):
    text: str = Field(min_length=1, max_length=120, description=(
        "One possible answer in plain words, without expert words. Example: 'The text is too close to the edge of its box'"))
    word: str | None = Field(None, description="The word from the pack for this answer, if there is one")

    @property
    def label(self) -> str:
        return f"{self.text} ({self.word})" if self.word else self.text


class Question(BaseModel):
    question: str = Field(min_length=1, max_length=120, description="A short question in plain words. Example: 'What is wrong with the lead cards?'")
    topic: str = Field(min_length=1, max_length=80, description=(
        "What the question is about. It must fit after 'I am not sure about'. Example: 'the space in the lead cards'"))
    answers: list[Answer] = Field(description="2 or 3 answers. 'I am not sure' and 'None of these' are added for you.")

    @property
    def labels(self) -> list[str]:
        return [*(a.label for a in self.answers), NOT_SURE, NONE]


class Review:
    """One better prompt that waits for the user's approval."""

    def __init__(self, field: str, said: str, better: str, words: list[str], missing: list[str]):
        self.field, self.said, self.better, self.words, self.missing = field, said, better, words, missing
        self.answer: dict | None = None
        self.done = threading.Event()

    def page(self) -> bytes:
        data = {"said": self.said, "better": self.better, "missing": self.missing,
                "words": [find_word(self.field, w) for w in self.words]}
        # "<" is escaped so that a prompt cannot close the script tag.
        text = json.dumps(data).replace("<", "\\u003c")
        return (HERE / "page.html").read_text(encoding="utf-8").replace("/*DATA*/null", text).encode()

    def approve(self, prompt: str) -> None:
        save_entry({
            "date": date.today().isoformat(),
            "field": self.field,
            "said": self.said,
            "words": [w for w in self.words if mentions(prompt, w)],
        })
        self.close({"status": "approved", "prompt": prompt, "instruction": (
            "The user approved this prompt. Do what it says and nothing more.")})

    def correct(self, said: str) -> None:
        self.close({"status": "not_right", "user_said": said, "instruction": (
            "Change nothing in the work. Write a new better prompt from the user's words and call show_prompt again. "
            "If their words are still unclear, call ask_meaning first.")})

    def close(self, answer: dict) -> None:
        self.answer = answer
        self.done.set()


REVIEWS: dict[str, Review] = {}
LOCK = threading.Lock()


def mentions(text: str, word: str) -> bool:
    """True if the text has the word, also as a plural or across two lines."""
    return re.search(rf"\b{re.escape(word)}s?\b", " ".join(text.split()), re.IGNORECASE) is not None


def find_word(field: str, name: str) -> dict:
    return next(w for w in PACKS[field] if w["word"] == name)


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


def save_entry(entry: dict) -> None:
    TASTE.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps([*load_entries(), entry], indent=2)
    # Write to a second file first, so a crash cannot destroy the saved words.
    part = TASTE.with_suffix(".part")
    part.write_text(text, encoding="utf-8")
    part.replace(TASTE)


class Handler(BaseHTTPRequestHandler):
    def reply(self, status: int, body: bytes, kind: str = "text/html; charset=utf-8") -> None:
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.end_headers()
        self.wfile.write(body)

    def review(self) -> Review | None:
        found = REVIEWS.get(self.path.strip("/"))
        if found and not found.done.is_set():
            return found
        self.reply(404, b"<title>Closed</title><h1>This page is closed.</h1><p>Go back to your AI.</p>")
        return None

    def do_GET(self) -> None:
        if found := self.review():
            self.reply(200, found.page())

    def do_POST(self) -> None:
        with LOCK:
            if not (found := self.review()):
                return
            try:
                body = json.loads(self.rfile.read(min(int(self.headers["Content-Length"]), 20_000)))
                [(kind, text)] = body.items()
                text = text.strip()
                if kind not in ("prompt", "correction") or not 0 < len(text) <= MAX_EDITED:
                    raise ValueError("not a prompt or a correction")
            except (ValueError, TypeError, AttributeError):
                return self.reply(400, b"Bad answer")
            found.approve(text) if kind == "prompt" else found.correct(text)
        self.reply(200, b"{}", "application/json")

    def log_message(self, *args) -> None:
        pass


@cache
def web_address() -> str:
    """Start the local page server once and return its address."""
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{httpd.server_port}"


mcp = MCPServer("youmeant", instructions=(
    "Use youmeant to turn a vague prompt into a clear one before you do the work. Use it in two cases. "
    "1. The user feels that a result is wrong but cannot name the problem, for example 'it looks messy', 'boring' or 'make it better'. "
    "2. The user asks for new work without the important details, for example 'build me a sign-in page'. "
    "Do not use it if the request already names the place and the exact change, or if the user wants no questions. "
    "Start with get_words, and change nothing before the user approves the better prompt."))


@mcp.tool()
def get_words(field: str) -> dict:
    """Start here when the user's request for a web page or a video is vague.
    Returns the steps to follow, the expert words of the field, and what the user's own words meant earlier.
    field: 'web' or 'video'."""
    words = pack(field)
    return {"steps": STEPS, "words": words, "earlier": [e for e in load_entries() if e["field"] == field][-20:]}


def ask_user(field: str, said: str, questions: list[Question], ctx: Context) -> Elicit[BaseModel] | None:
    """Build the form. Return None if the AI app cannot show a form."""
    words = [a.word for q in questions for a in q.answers if a.word]
    check_words(field, words)
    if not 1 <= len(questions) <= 3:
        raise ToolError("Give 1 to 3 questions.")
    if any(not 2 <= len(q.answers) <= 3 or len(set(q.labels)) != len(q.labels) for q in questions):
        raise ToolError("Give each question 2 or 3 different answers.")
    if not words:
        raise ToolError("At least one answer needs a word from the pack, so the user can learn it.")
    forms = ctx.client_capabilities and ctx.client_capabilities.elicitation
    if not forms or (forms.url and not forms.form):
        return None
    form = create_model(
        "Meaning",
        **{f"answer_{n}": (Literal[tuple(q.labels)], Field(title=q.question)) for n, q in enumerate(questions, 1)},
        more=(str, Field("", title="Anything to add? Use your own words.", max_length=2000)))
    return Elicit(f'You wrote: "{said}". What do you mean?', form)


@mcp.tool()
def ask_meaning(field: str, said: str, questions: list[Question],
                answer: Annotated[ElicitationResult[BaseModel], Resolve(ask_user)]) -> dict:
    """Ask the user 1 to 3 short questions to find what they mean, before you change anything.
    said: the user's first prompt, in their own words.
    Returns the answers and what to do next."""
    if not isinstance(answer, AcceptedElicitation):
        return {"status": "closed", "instruction": (
            "The user closed the questions. Change nothing. Ask in the chat what they want. "
            "If you list problems, keep each expert word in parentheses, so the user learns it. "
            "When they answer, write the better prompt and call show_prompt, unless they want no questions.")}
    write = "Change nothing in the work yet. Write the better prompt from the answers and call show_prompt."
    if answer.data is None:
        lines = [line for n, q in enumerate(questions, 1)
                 for line in (f"{n}. {q.question}", *(f"   {letter}) {label}" for letter, label in zip("abcde", q.labels)))]
        return {"status": "ask_in_chat", "questions": "\n".join(lines), "instruction": (
            f"Show these questions to the user and wait for the answers. {write} "
            f"For each '{NOT_SURE}', add this line to it: 'I am not sure about [topic]. Give me two options before you change it.'")}
    picked = [getattr(answer.data, f"answer_{n}") for n in range(1, len(questions) + 1)]
    more = answer.data.more.strip()
    if not more and set(picked) == {NOT_SURE}:
        return {"status": "not_sure", "instruction": (
            "Change nothing. Call ask_meaning one more time with easier questions, and give an example in each answer. "
            "If this was already the easier round, do not ask again. Write the better prompt from what you know, "
            "say in it what the user is not sure about, ask for two options, and call show_prompt.")}
    if not more and set(picked) <= {NOT_SURE, NONE}:
        return {"status": "none", "instruction": (
            "Change nothing. Ask one plain question in the chat: 'What did you try to do when it felt wrong?' "
            "For new work, ask: 'What must people be able to do there?'")}
    return {
        "status": "answered",
        "answers": [{"question": q.question, "answer": p} for q, p in zip(questions, picked)],
        "user_said": more,
        "add_to_prompt": [f"I am not sure about {q.topic}. Give me two options before you change it."
                          for q, p in zip(questions, picked) if p == NOT_SURE],
        "instruction": write + " The user's own words matter more than your answers. Put each line of add_to_prompt in it.",
    }


@mcp.tool()
def show_prompt(field: str, said: str, better: str, words: list[str], missing: list[str]) -> dict:
    """Show the user their first prompt next to the better prompt in the browser, so they can edit and approve it.
    said: the user's first prompt, exactly as they wrote it. better: the clear prompt, 1,000 characters or fewer.
    words: the words from the pack that the better prompt uses. The page explains them.
    missing: 1 to 3 short lines that name what the first prompt lacked, such as 'The place: the lead cards on the leads page'.
    Describe the prompt and do not judge the user. Returns the id for get_prompt."""
    check_words(field, words)
    said, better, missing = said.strip(), better.strip(), [m.strip() for m in missing]
    if not said or not better:
        raise ToolError("Give the first prompt and the better prompt.")
    if len(better) > MAX_BETTER:
        raise ToolError(f"The better prompt has {len(better)} characters. Use {MAX_BETTER} or fewer.")
    if unused := [w for w in words if not mentions(better, w)]:
        raise ToolError(f"The better prompt does not contain: {', '.join(unused)}. Use each word in it, or leave the word out.")
    if not 1 <= len(missing) <= 3 or not all(missing):
        raise ToolError("Give 1 to 3 lines that say what the first prompt lacked.")
    key = secrets.token_urlsafe(16)
    REVIEWS[key] = Review(field, said, better, list(dict.fromkeys(words)), missing)
    with LOCK:
        link = f"{web_address()}/{key}"
    return {"id": key, "link": link, "opened_in_browser": webbrowser.open(link)}


@mcp.tool()
def get_prompt(id: str) -> dict:
    """Get the prompt that the user approved, with their edits, or their correction.
    Waits up to 45 seconds. If the status is 'waiting', call it again."""
    if id not in REVIEWS:
        raise ToolError("Unknown id. Call show_prompt again.")
    return REVIEWS[id].answer if REVIEWS[id].done.wait(45) else {"status": "waiting"}


@mcp.tool()
def my_words() -> list[dict]:
    """List every expert word that the user has learned, with its meaning and the sentence to tell an AI."""
    # Entries from versions 0.2 and 0.3 have one word in "picked".
    seen = dict.fromkeys((e["field"], w) for e in load_entries() for w in e.get("words", [e.get("picked")]))
    return [{"field": f, **w} for f, name in seen for w in PACKS.get(f, []) if w["word"] == name]


if __name__ == "__main__":
    mcp.run()
