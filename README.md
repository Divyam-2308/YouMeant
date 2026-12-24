# YouMeant

You know what you want from an AI, but you do not know the expert words for it.
YouMeant turns your vague prompt into a clear one, and you learn the words.

You write: "This page doesn't look good, fix it." Before the AI changes anything, it asks up to three questions:

> What is wrong with the lead cards?
> - The text is too close to the edge of its box (padding)
> - The boxes are too close to each other (margin)
> - The most urgent leads are not first (priority order)
> - I am not sure
> - None of these

Then your browser shows what you wrote next to a clearer prompt:

> On the leads page, add more padding inside the lead cards, so the text does not touch the edges.
> Keep the colors and the order of the list. Do not change other parts.

- **You decide**: edit the prompt, use it, or say "This is not what I mean". The AI starts only after you approve.
- **You learn**: the page shows what your prompt lacked and explains the new words.
- **Next time**: YouMeant remembers what your words meant, so the questions get better.

It also helps with new work, such as "Build me a sign-in page."

It works for web pages and videos. Each field is one file in `words/`, so a new field needs no new code.
YouMeant needs no API key, and your answers stay on your computer in `~/.youmeant/`.

## Install

You need Python 3.11 or newer. Run these commands in this folder:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

On Windows, keep the folder path short. A very long path stops one library from loading.

## Connect

Claude Code:

```powershell
claude mcp add --scope user youmeant -- "$PWD\.venv\Scripts\python.exe" "$PWD\server.py"
```

Other AI apps that support MCP: add a local (stdio) server with the same program and the same file.

Then use your own words, for example: "this page looks messy, make it better" or "build me a sign-in page".

## Test

```powershell
.venv\Scripts\python -m pytest test_server.py
```

The full plan is in [SPEC.md](SPEC.md).
