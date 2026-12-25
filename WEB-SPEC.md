# YouMeant web page: spec, version 0.7

## Goal
A person opens the page, understands YouMeant, and connects it to their coding tool.
They need no account, no download of the code and no Python setup.

## Decisions
- YouMeant stays a local server. The answers of the user stay on their computer.
- The website is a landing page. It has no account, no database and no tracking.
- The page is one static file, `docs/index.html`. It has no build step.
- GitHub Pages can publish the folder `docs` without more settings.

## How the connection works
Each coding tool starts YouMeant with this command:

```
uvx --from git+https://github.com/Divyam-2308/YouMeant youmeant
```

- `uvx` is part of uv. It gets Python and the libraries by itself.
- The user must install uv one time. The user also needs git.
- `pyproject.toml` makes this command possible. `server.py` does not change.
- The repository must be public. If it is private, the command fails for other people.

## Page, from top to bottom

### 1. First screen
- It keeps the style of the Aura picture: soft light, thin lines, much space and a centered headline.
- The page fills the full width of the screen. It has no frame around it.
- It does not use the colors or the typeface of that picture. See "The look of YouMeant".
- Top bar: the name, links to the sections, and a "Connect" button.
- Headline, one sentence of explanation, and two buttons: "Connect your tool" and "Try an example".
- A row shows the logos of the coding tools. A click on a logo opens the steps for that tool.
- The name appears when the cursor or the keyboard focus is on a logo. Screen readers also read the name.
- The logos are in `docs/icons`. They belong to their owners, and the page does not change them.
- The page does not claim users or partners that YouMeant does not have.

### 2. Try an example
- The visitor sees a vague prompt and the question that YouMeant asks.
- The visitor clicks an answer. The page shows the clear prompt and the new word.
- The example runs in the page. It sends nothing.

### 3. Connect
- Step 1: install uv. There is one command for Windows and one for macOS and Linux.
- Step 2: pick a coding tool and connect it.
- Step 3: open a new chat and write a vague prompt.

| Tool | How to connect | Other way |
|---|---|---|
| Claude Code | one command | none |
| Cursor | connect button | JSON for `~/.cursor/mcp.json` |
| VS Code | connect button | JSON for `~/.copilot/mcp-config.json` |
| Codex | one command | none |
| Antigravity | one command | JSON for `~/.gemini/config/mcp_config.json` |
| Devin (was Windsurf) | one command | JSON for its config file |
| Other tool | JSON | none |

- Commands use `"--"` with quotes. PowerShell removes `--` without quotes for tools that npm installed.
- Each command and each JSON block has a "Copy" button. The button shows "Copied" after a click.
- If the browser blocks the copy, the page selects the text and tells the user to press Ctrl+C.

### 4. Privacy
- Say where the words are saved, and that the user's own AI also sees them.

## The look of YouMeant
The design shows what YouMeant does: a vague thought becomes a clear prompt.

| Part of the design | Meaning |
|---|---|
| Handwriting | the user's own words |
| Clean type | the clear prompt and all other text |
| Tangled grey lines that become parallel teal lines | the thought becomes clear |
| Yellow marker | what the user meant |

- The logo is `docs/logo.svg`: the name in bold, soft letters. One yellow thread makes loose loops behind "you".
  The same thread then runs straight under "meant". The loops are the unclear thought, and the line is the clear one.
- The colors are deep teal, mint, fog grey and marker yellow. The picture in the README uses the same teal and yellow.
- Yellow marks only what the user meant. Buttons and links are not yellow.
- The lines tangle at the cursor and follow it. Behind the cursor, they repair themselves into straight lines.
- If the cursor stops or leaves, the tangle goes back to its place on the left. Then nothing moves.
- When the page opens, the tangle moves from left to right one time by itself. Phone users see it this way.
- The tangle is small near the text and the buttons, so it does not cover them.

## Quality rules
- The page works at a width of 360 pixels. The page itself never scrolls sideways.
- All controls work with the keyboard, and the focus is visible.
- Without JavaScript, a visitor can still reach and read all commands.
- If the user asks for less motion, nothing moves.

## Not in this version
- An online server, sign-in, a dashboard, dark mode and other languages
- Publishing the page, making the repository public, and a package on PyPI

## How to test
1. Run `python -m pytest`. The tests decode each connect button and read each command and JSON block.
   All of them must start the same server.
2. Start the package with `uvx` from the project folder. It must list three tools over MCP.
3. Run the Claude Code, Antigravity and VS Code setup with temporary settings. Read the saved settings.
4. Open the page at 1280 and 360 pixels. Use each tool tab, each answer and the copy button.
