# YouMeant

**Say it in your own words. Your AI asks what you mean, and you learn the expert word.**

![Your project already has an invoice app. You write "Make a tool that reminds customers to pay". YouMeant asks where the reminders should go. You pick "Inside my invoice app (integration)". Your AI does the work, then shows the clear prompt and the meaning of "integration".](docs/how-it-works.svg)

Many people know what they want from an AI, but not the expert words for it. They write a vague prompt, the AI guesses, and the result is often wrong.
YouMeant is a small [MCP](https://modelcontextprotocol.io) server that fixes the prompt before the work starts. It works in every field: apps, writing, spreadsheets, video, business and more.

## How it works

1. You write a vague prompt. YouMeant starts by itself.
2. Your AI looks at the real work first, then asks one or two questions in a form. You click the answers.
3. YouMeant builds a clear prompt from your answers, and your AI starts the work.
4. The final message shows what you wrote, a clear prompt that you can copy, what the AI assumed, the new word, and what to add next time.

- **It stays quiet** for clear requests, bugs, questions and routine steps.
- **Wrong note?** Say so in your own words. The AI undoes that change and asks once more.
- **It remembers** what your words meant, so the next questions get better.
- **It is private.** YouMeant needs no API key. Your answers stay on your computer in `~/.youmeant/`. Your own AI also sees them.

## Does it start at the right time?

A tool that asks too often is worse than no tool. Before the AI makes something, it writes down how you could be surprised. YouMeant then decides if it must ask. I tested this with a real AI:

| Prompts | YouMeant started | Goal |
|---|---|---|
| 12 requests that fit two different results | **9 of 12** | 9 or more |
| 12 requests that fit only one result | **1 of 12** | 1 or fewer |

A separate AI wrote these 24 cases: 24 people, 24 fields and several languages. I locked the rules before I opened them.
All 9 forms had the answer that the person really wanted.
An earlier version failed the same kind of test with 5 of 12. I then changed the rules and used 24 new cases.
This is a small trial with one run for each case, so expect it to miss about one unclear request in four.
After this test, I changed the first line of the instructions, because Codex did not start YouMeant. In Codex, it then asked for 6 of 6 unclear requests and 0 of 6 clear ones. I wrote those 12 requests myself.
A test with five people is planned but not done.

## Design decisions

- **No fixed word list.** Version 0.5 had lists for web pages and videos. A list can never cover every field, so now the user's AI gives the word and YouMeant checks the format.
- **The note comes last.** In tests, the AI skipped a note before the work in every run. A template for the final message solved it.
- **Bad questions never reach the user.** The server refuses a question with too many answers, a word without a meaning, or an answer that is too long for the form.
- **"I am not sure" is a real answer.** The AI then shows two options and waits. It does not guess.
- **No form? It still works.** If the AI app cannot show a form, or closes it by itself, the same questions appear in the chat.

[SPEC.md](SPEC.md) has the full product spec. The server is one file, [server.py](server.py), with 96 automatic tests in [test_server.py](test_server.py).

## Try it

1. Open [the YouMeant page](https://divyam-2308.github.io/YouMeant/#connect) and click "Add to Claude Code". The [Claude desktop app](https://claude.com/download) opens with a message that is ready.
2. Read the message and send it. Claude connects YouMeant. If uv or git is missing, Claude asks you before it installs it.
3. Quit the Claude app and open it again.

You need no terminal and no Python setup. The same page has cards or a guide for Cursor, VS Code, Codex, Antigravity, Devin and other tools.

Then start a new chat and write a prompt in your own words, for example "this email sounds weird, fix it" or "my customer sheet is a mess".

## Use it as a plugin

First install [uv](https://docs.astral.sh/uv/) and git. Then type this in Claude Code:

```
/plugin install youmeant --marketplace Divyam-2308/YouMeant
```

The plugin contains no code of its own. It starts this command, which downloads YouMeant from this repository and its libraries from PyPI:

```
uvx --from git+https://github.com/Divyam-2308/YouMeant youmeant
```

YouMeant saves your first prompts and the words you learned in `~/.youmeant/taste.json`. YouMeant sends them nowhere, but your own AI sees them. Delete the file to remove them.

## Run the tests

You need Python 3.11 or newer. These commands are for Windows PowerShell:

```powershell
git clone https://github.com/Divyam-2308/YouMeant.git
cd YouMeant
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m pytest test_server.py
```

Keep the folder path short. On Windows, a very long path stops one library from loading.
On macOS and Linux, use `.venv/bin/python` in place of `.venv\Scripts\python`. I tested only on Windows.

## Known limits

- Claude Code and Antigravity connect without a terminal only in their desktop apps. Devin needs a terminal or a settings file.
- Fixed texts, such as "I am not sure", are always in English.
- YouMeant does not check that the meaning of a word is correct. It depends on your AI.

## License

Copyright (c) 2026 Divyam Jain. YouMeant uses the [PolyForm Strict License 1.0.0](LICENSE).

- You can use YouMeant for free for personal and other noncommercial purposes.
- You cannot change it, share copies of it, publish it under another name, or sell it.
- For work in a company, or for any other use, [ask me first](https://github.com/Divyam-2308/YouMeant/issues).

The [license](LICENSE) has the exact terms. Versions before this change used the MIT license.
