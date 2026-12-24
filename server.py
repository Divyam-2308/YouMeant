"""YouMeant: say it in plain words, pick by eye, learn the expert word.

Install: pip install "mcp>=2"
Run:     python server.py   (an AI app starts this for you, over MCP stdio)
"""
import base64
import json
import os
import secrets
import threading
import webbrowser
from datetime import date
from functools import cache
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Annotated, Literal

from mcp.server import MCPServer
from mcp.server.mcpserver import AcceptedElicitation, Context, Elicit, ElicitationResult, Image, Resolve
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import BaseModel, Field, create_model

import shots

HERE = Path(__file__).parent
TASTE = Path(os.environ.get("YOUMEANT_HOME", Path.home() / ".youmeant")) / "taste.json"
PACKS = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted((HERE / "words").glob("*.json"))}

STEPS = """How to help this user. They do not know expert words, so never ask them to use one.
Change nothing before they answer. If their request is already clear, do not ask: do the work.
1. Look at the real work. Match their plain words to two or three different words in this pack.
   Use 'taste' to choose better guesses: it shows what the same plain words meant before.
   Make the guesses different in kind. One must be about using the page, not its look: a wrong order,
   something hard to find or something missing. Name the page or tab, because the problem can be in another one.
2. Call ask_meaning with those guesses. Follow the instruction that it returns.
If they are not sure, let them pick by eye:
3. Make 1 to 3 better versions and call make_choices. Lead each one with a different word, but finish it:
   it must be a version that you would be proud to deliver, not a rough test of one idea.
   Keep what already looks good. Do not only remove things. Never make a page plainer just to make it different.
   If the page is running, give its address and write CSS only. YouMeant puts your CSS on the real page.
   Do not draw a real page again by hand: the copy always looks worse. Use html only when there is no page to open
   (video, new work, or a page behind a sign-in). Then add the current version as a choice with no word.
   HTML previews are 1280x800, with inline CSS and no scripts. For video, use CSS animation for the movement.
4. Look at the pictures that make_choices returns. Be strict: compare each version with the current one.
   Fix or drop every version that is broken or not clearly better, and call make_choices again.
   If none is clearly better, do not call show_choices. Tell the user that the page already looks good,
   and ask what they were trying to do there when it felt wrong.
5. Call show_choices with the id. Ask the user to pick in the browser.
6. Call get_choice. If it says 'waiting', call it again, or ask the user to tell you when they have picked.
7. Follow the returned instruction and the user's own words in the real work. Then use the new word once, in a simple sentence.
   If they picked none, or the current version, do not make more of the same. Their problem is probably not the look."""


class Choice(BaseModel):
    css: str | None = Field(None, description="With a page address: the CSS to add to the real page")
    html: str | None = Field(None, description="Without a page address: a complete HTML document. Inline CSS only. Scripts do not run.")
    word: str | None = Field(None, description="The word from the pack that this choice shows. Leave out for the current version.")
    benefit: str | None = Field(None, max_length=90, description=(
        "What gets better for the user, in plain words, without expert words. Example: 'You see your next jobs first.'"))
    instruction: str | None = Field(None, description="The exact change to make in the real work if the user picks this")


class Guess(BaseModel):
    word: str = Field(description="The word from the pack that you think the user means")
    question: str = Field(min_length=1, max_length=120, description=(
        "A short, plain question that names the place, without expert words. "
        "Example: 'Is the space inside the lead cards too small?'"))
    instruction: str = Field(min_length=1, description="The exact change to make in the real work if this guess is right")

    @property
    def label(self) -> str:
        return f"{self.question} ({self.word})"


NOT_SURE = "I am not sure. Show me pictures."
SOMETHING_ELSE = "Something else"


class Round:
    def __init__(self, field: str, choices: list[Choice], pictures: list[bytes] | None):
        self.field, self.question, self.choices, self.pictures = field, "", choices, pictures
        self.answer: dict | None = None
        self.done = threading.Event()

    def page(self) -> bytes:
        numbers = iter(range(1, len(self.choices) + 1))
        previews = ([{"picture": "data:image/png;base64," + base64.b64encode(p).decode()} for p in self.pictures]
                    if self.pictures else [{"html": c.html} for c in self.choices])
        data = {
            "question": self.question,
            "choices": [{"label": str(next(numbers)) if c.word else "Now", "benefit": c.benefit if c.word else "The page as it is now.", **p}
                        for c, p in zip(self.choices, previews)],
        }
        # "<" is escaped so that a preview cannot close the script tag.
        text = json.dumps(data).replace("<", "\\u003c")
        return (HERE / "page.html").read_text(encoding="utf-8").replace("/*DATA*/null", text).encode()

    def pick(self, index: int | None, said: str) -> dict | None:
        """Save the answer and return the word to teach, if there is one."""
        chosen = None if index is None else self.choices[index]
        save_pick({
            "date": date.today().isoformat(),
            "field": self.field,
            "picked": (chosen.word or "current version") if chosen else None,
            "passed": [c.word for c in self.choices if c.word and c is not chosen],
            "said": said,
        })
        word = find_word(self.field, chosen.word) if chosen and chosen.word else None
        if chosen is None:
            result = "The user picked none of the versions. Their words say what matters. Do not make more of the same."
        elif word is None:
            result = "The user prefers the current version. " + (
                "Change only what their words ask for." if said else
                "Change nothing yet. Ask what they were trying to do on the page when it felt wrong.")
        else:
            result = chosen.instruction
        self.answer = {"instruction": result, "user_said": said, "word": word}
        self.done.set()
        return word


ROUNDS: dict[str, Round] = {}
LOCK = threading.Lock()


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


def load_picks() -> list[dict]:
    return json.loads(TASTE.read_text(encoding="utf-8")) if TASTE.exists() else []


def save_pick(entry: dict) -> None:
    TASTE.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps([*load_picks(), entry], indent=2)
    # Write to a second file first, so a crash cannot destroy the saved taste.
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

    def round(self) -> Round | None:
        found = ROUNDS.get(self.path.strip("/"))
        if found and not found.done.is_set():
            return found
        self.reply(404, b"<title>Closed</title><h1>This page is closed.</h1><p>Go back to your AI to see new choices.</p>")
        return None

    def do_GET(self) -> None:
        if found := self.round():
            self.reply(200, found.page())

    def do_POST(self) -> None:
        with LOCK:
            if not (found := self.round()):
                return
            try:
                body = json.loads(self.rfile.read(min(int(self.headers["Content-Length"]), 20_000)))
                index, said = body["pick"], str(body["said"])[:2000].strip()
                if index is not None and not (type(index) is int and 0 <= index < len(found.choices)):
                    raise ValueError("no such choice")
            except (ValueError, KeyError, TypeError):
                return self.reply(400, b"Bad answer")
            word = found.pick(index, said)
        self.reply(200, json.dumps(word).encode(), "application/json")

    def log_message(self, *args) -> None:
        pass


@cache
def web_address() -> str:
    """Start the local page server once and return its address."""
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{httpd.server_port}"


mcp = MCPServer("youmeant", instructions=(
    "Use youmeant when the user feels that a result is wrong but cannot name the problem, "
    "for example 'it looks messy', 'too much', 'boring' or 'make it better'. Start with get_words, and change nothing before the user answers."))


@mcp.tool()
def get_words(field: str) -> dict:
    """Start here when the user cannot name what is wrong with a web page or a video.
    Returns the expert words of the field, the user's taste from earlier picks, and the steps to follow.
    field: 'web' or 'video'."""
    words = pack(field)
    picks = [p for p in load_picks() if p["field"] == field]
    return {"steps": STEPS, "words": words, "taste": picks[-20:]}


def ask_user(field: str, said: str, guesses: list[Guess], ctx: Context) -> Elicit[BaseModel] | None:
    """Build the question. Return None if the AI app cannot show a form."""
    check_words(field, [g.word for g in guesses])
    if not 2 <= len(guesses) <= 3 or len({g.word for g in guesses}) != len(guesses):
        raise ToolError("Give 2 or 3 guesses, each with a different word.")
    forms = ctx.client_capabilities and ctx.client_capabilities.elicitation
    if not forms or (forms.url and not forms.form):
        return None
    answers = (*(g.label for g in guesses), NOT_SURE, SOMETHING_ELSE)
    form = create_model(
        "Meaning",
        meaning=(Literal[answers], Field(title="What do you mean?")),
        more=(str, Field("", title="Anything to add? Use your own words.", max_length=2000)))
    return Elicit(f'You said: "{said}". Are you trying to say one of these?', form)


@mcp.tool()
def ask_meaning(field: str, said: str, guesses: list[Guess],
                answer: Annotated[ElicitationResult[BaseModel], Resolve(ask_user)]) -> dict:
    """Ask the user "Are you trying to say one of these?" before you change anything.
    said: the user's own words. guesses: 2 or 3 different problems that they could mean, the most likely one first.
    Returns the instruction to follow."""
    if not isinstance(answer, AcceptedElicitation):
        return {"status": "closed", "instruction": (
            "The user closed the question. Change nothing. Ask in the chat what they want. "
            "If you list the guesses, keep each expert word in parentheses, so the user learns it.")}
    if answer.data is None:
        lines = [*(g.label for g in guesses), NOT_SURE, SOMETHING_ELSE]
        return {
            "status": "ask_in_chat",
            "question": "\n".join(["Are you trying to say one of these?", *(f"{n}. {line}" for n, line in enumerate(lines, 1))]),
            "instruction": "Show this question to the user and wait. Then follow the instruction of the guess that they choose. "
                           "If they are not sure, call make_choices.",
        }
    meaning, more = answer.data.meaning, answer.data.more.strip()
    if meaning == NOT_SURE:
        return {"status": "not_sure", "user_said": more, "instruction": "Follow the steps for a user who is not sure: call make_choices."}
    guess = next((g for g in guesses if g.label == meaning), None)
    with LOCK:
        save_pick({
            "date": date.today().isoformat(),
            "field": field,
            "picked": guess.word if guess else None,
            "passed": [g.word for g in guesses if g is not guess],
            "said": f"{said} / {more}" if more else said,
        })
    if guess is None:
        return {"status": "something_else", "user_said": more, "instruction": (
            "Make new guesses from the user's words and call ask_meaning again." if more else
            "Change nothing. Ask one plain question: which part of the work feels wrong?")}
    return {"status": "answered", "instruction": guess.instruction, "user_said": more, "word": find_word(field, guess.word)}


@mcp.tool()
def make_choices(field: str, choices: list[Choice], page: str | None = None) -> list[str | Image]:
    """Make better versions of the user's work and look at them yourself, before the user sees them.
    page: the address of the running page, such as http://localhost:3000/leads. Give css for each choice. The current version is added for you.
    Without a page: give html for each choice, and the current version as a choice with no word.
    Returns an id and one picture of each version. Call show_choices only when each version is clearly better than the current one."""
    names = [c.word for c in choices]
    check_words(field, [n for n in names if n])
    if len(set(names)) != len(names):
        raise ToolError("Each choice must show a different word. Only one choice can be the current version.")
    if any(c.word and not (c.instruction and c.benefit) for c in choices):
        raise ToolError("Each choice with a word needs a benefit and an instruction.")
    pictures = None
    if page:
        if not 1 <= len(choices) <= 3 or not all(c.word and c.css for c in choices):
            raise ToolError("With a page, give 1 to 3 choices, each with a word and css. The current version is added for you.")
        if any("</" in c.css for c in choices):
            raise ToolError("Give plain CSS, without HTML tags.")
        try:
            pictures = shots.take(page, ["", *(c.css for c in choices)])
        except shots.NoPicture as e:
            raise ToolError(f"{e} If you cannot fix this, leave out page and give html.") from None
        choices = [Choice(), *choices]
        if len(set(pictures)) != len(pictures):
            raise ToolError("Two of the pictures are the same, so some CSS changed nothing. Check the selectors.")
        seen = pictures
    elif not 2 <= len(choices) <= 4 or not all(c.html for c in choices):
        raise ToolError("Without a page, give 2 to 4 choices, each with html.")
    else:
        try:
            seen = shots.draw([c.html for c in choices])
        except shots.NoPicture:
            seen = []  # the user can still see the versions in their own browser
    key = secrets.token_urlsafe(16)
    ROUNDS[key] = Round(field, choices, pictures)
    result: list[str | Image] = [
        f"id: {key}\nCompare each version with the current one. Show them only if each is clearly better. "
        "If the pictures do not show the user's real page, such as a sign-in or an empty page, leave out page and give html."]
    for c, picture in zip(choices, seen):
        result += [c.word or "current version", Image(data=picture, format="png")]
    return result


@mcp.tool()
def show_choices(id: str, question: str) -> dict:
    """Show the versions from make_choices in the user's browser, so they can pick one by eye.
    question: one plain sentence, such as 'Which one would you like to use every day?'."""
    if id not in ROUNDS:
        raise ToolError("Unknown id. Call make_choices first.")
    ROUNDS[id].question = question
    with LOCK:
        link = f"{web_address()}/{id}"
    return {"id": id, "link": link, "opened_in_browser": webbrowser.open(link)}


@mcp.tool()
def get_choice(id: str) -> dict:
    """Get the user's pick, their own words and the exact instruction to follow.
    Waits up to 45 seconds. If the status is 'waiting', call it again."""
    if id not in ROUNDS:
        raise ToolError("Unknown id. Call make_choices again.")
    done = ROUNDS[id].done.wait(45)
    return {"status": "picked", **ROUNDS[id].answer} if done else {"status": "waiting"}


@mcp.tool()
def my_words() -> list[dict]:
    """List every expert word that the user has learned, with its meaning and the sentence to tell an AI."""
    seen = dict.fromkeys((p["field"], p["picked"]) for p in load_picks() if p["picked"])
    return [{"field": f, **w} for f, name in seen for w in PACKS.get(f, []) if w["word"] == name]


if __name__ == "__main__":
    mcp.run()
