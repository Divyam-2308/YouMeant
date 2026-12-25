# YouMeant

You know what you want from an AI, but you do not know the expert words for it.
YouMeant turns your vague prompt into a clear one, and you learn the words.

You write: "This page doesn't look good, fix it." YouMeant starts by itself and asks one or two questions in your AI app:

> What is wrong with the leads page?
> - Text is too close to the card edge (padding)
> - Cards are too close together (margin)
> - Urgent leads are not first (priority order)
> - I am not sure
> - None of these

You click an answer and your AI starts the work. When it is done, it shows a short note:

> **I understood:** Change only this on the leads page. Add more padding inside the lead cards, so the text does not touch the edges.
>
> **New word:** padding. The space inside a box, between its edge and its content.
>
> **Next time, add:** the place and the exact problem.

- **No extra steps**: you do not leave your AI app, and you do not have to type.
- **Wrong note?** Say so in your own words. The AI undoes that change and asks once more.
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
