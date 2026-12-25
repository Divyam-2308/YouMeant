# YouMeant

You know what you want from an AI, but you do not know the expert words for it.
YouMeant turns your vague prompt into a clear one, and you learn the words.

It works in every field: apps, writing, spreadsheets, video, business and more.

You write: "The app should check if a business website is outdated." YouMeant starts by itself and asks one or two questions in your AI app:

> Which mistake is worse?
> - Calling a good site outdated (false positive)
> - Missing an outdated site (false negative)
> - I am not sure
> - None of these

You click an answer and your AI starts the work. When it is done, it shows a short note:

> **I understood:** Build the check that decides if a business website is outdated. Avoid false positives: if the result is not clear, do not call the site outdated.
>
> **New word:** false positive. The check says yes, but the true answer is no.
>
> **Next time, add:** which mistake is worse.

- **No extra steps**: you do not leave your AI app, and you do not have to type.
- **No extra questions**: it stays quiet for clear requests, bugs, questions and routine steps.
- **Wrong note?** Say so in your own words. The AI undoes that change and asks once more.
- **Next time**: YouMeant remembers what your words meant, so the questions get better.

YouMeant needs no API key, and your answers stay on your computer in `~/.youmeant/`. Your own AI also sees them.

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

Then use your own words, for example: "this email sounds weird, fix it" or "my customer sheet is a mess".

## Test

```powershell
.venv\Scripts\python -m pytest test_server.py
```

The full plan is in [SPEC.md](SPEC.md).
