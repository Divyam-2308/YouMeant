# YouMeant

You see that an AI result is wrong, but you do not know the expert word for the problem.
YouMeant helps you say it.

You write: "the dashboard looks messy". Before the AI changes anything, it asks:

> Are you trying to say one of these?
> - Are the parts of the dashboard in the wrong place? (layout)
> - Is the space inside the cards too small? (padding)
> - Are the cards too close to each other? (margin)
> - I am not sure. Show me pictures.
> - Something else

- **Pick a guess**: the AI makes that change, and you learn the word.
- **Not sure**: you see a few versions side by side in your browser and pick one by eye.
- **Next time**: YouMeant remembers what your words meant, so the guesses get better.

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

Then say what feels wrong in your own words, for example: "this page looks messy, make it better".

## Test

```powershell
.venv\Scripts\python -m pytest test_server.py
```

The full plan is in [SPEC.md](SPEC.md).
