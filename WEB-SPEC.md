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
- One line below the buttons: "No login required. Just connect the AI coding tool you already use."
- A row shows the logos of the coding tools. A click on a logo goes to the cards in "Connect".
- The name appears when the cursor or the keyboard focus is on a logo. Screen readers also read the name.
- The logos are in `docs/icons`. They belong to their owners, and the page does not change them.
- The page does not claim users or partners that YouMeant does not have.

### 2. Watch it work
- A short video shows YouMeant in a real coding tool. It is in its own section, above "Try an example".
- The video is a recording of a real Claude Code session with YouMeant. No step is drawn or invented.
- The project in the video is a small invoice app. The prompt is the same as in "Try an example".
- The video shows four moments:
  1. The user types the vague prompt.
  2. YouMeant asks its question in a form.
  3. The user picks an answer.
  4. The YouMeant note shows the clear prompt and the new word.
- The video is about 15 to 18 seconds long. It has no sound, and it starts again by itself.
- The video plays only while it is on the screen.
- The waiting time is cut, and some parts run faster. A line next to the video says this.
- The video shows no name, no email address and no private folder.
- The files are `docs/demo.mp4` and `docs/demo.jpg`. The picture shows before the video loads.
- The video is 2 MB or smaller. It loads only when the visitor scrolls near it.
- The video has controls, so the visitor can stop it.
- If the user asks for less motion, the video does not start by itself.

### 3. Try an example
- The example shows the question of version 0.8: add to it, or make a separate one?
- The first sentence says what the project already has: an invoice app.
- The visitor sees a prompt for a new tool and the question that YouMeant asks. The question has the mark "YouMeant asks".
- The visitor clicks an answer. The page shows the YouMeant note with the clear prompt and the new word.
- YouMeant 0.8 must accept the question and return the same clear prompt. `test_page.py` checks this.
- The example runs in the page. It sends nothing.

### 4. Connect
- The section starts with one card for each tool, as on the Framer MCP page. The card shows the logo, the name and one action.
- "Add to [tool]" connects the tool with one click. Then the user confirms or sends the ready message.
- "View install guide" opens the guide of that tool, lower on the page. These tools have no public install link for YouMeant.
- Wide screens show four cards in a row. Phones show one card in a row.
- Below the cards there are three steps:
  1. Install uv, if the user does not have it. In Claude Code, Codex and Antigravity, the AI does this after it asks.
  2. The install guide has one closed part for each tool. It is also the help if a card does nothing.
  3. Open a new chat and write a vague prompt.

| Tool | How to connect | Other way |
|---|---|---|
| Claude Code | card with a ready message | the same message to paste |
| Cursor | card | JSON for `~/.cursor/mcp.json` |
| VS Code | card | JSON for `~/.copilot/mcp-config.json` |
| Codex | card with a ready message | one command |
| Antigravity | card with a ready message | the same message to paste, or JSON for `~/.gemini/config/mcp_config.json` |
| Devin (was Windsurf) | one command | JSON for its config file |
| Other tool | JSON | none |

- The Claude Code card uses a `claude://code/new` link. It opens the Claude desktop app, not a terminal.
- The Codex card uses a `codex://new` link.
- The Antigravity card uses an `antigravity://open` link. It opens the Antigravity app, not Antigravity IDE. Both read the same settings file.
- These links open the tool with a message in the input box. The user reads the message and sends it.
- The message tells the AI to check uv and git, to ask before it installs them, and to run the command of that tool.
- If the `claude` command is missing, Claude adds YouMeant to `~/.claude.json`. The desktop app reads this file.
- If the `agy` command is missing, Antigravity adds YouMeant to `~/.gemini/config/mcp_config.json`.
- The page shows no terminal command for Claude Code and Antigravity. Their install guides show the ready message with a "Copy" button.
- The links of Claude Code, Codex and Antigravity need the desktop app of that tool.
- Commands use `"--"` with quotes. PowerShell removes `--` without quotes for tools that npm installed.
- Each command and each JSON block has a "Copy" button. The button shows "Copied" after a click.
- If the browser blocks the copy, the page selects the text and tells the user to press Ctrl+C.

### 5. Privacy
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
1. Run `python -m pytest`. The tests decode each "Add to" card and read each command and JSON block.
   All of them must start the same server.
2. Start the package with `uvx` from the project folder. It must list three tools over MCP.
3. Open the Claude Code card and the Antigravity card. Each app must show the ready message. No terminal opens.
4. Run the Claude Code, Antigravity and VS Code setup with temporary settings. Read the saved settings.
5. Open the page at 1280 and 360 pixels. Use each card, each answer and the copy button.
6. Scroll to the video at both widths. It must start by itself, repeat, and stop with its controls.
7. Turn on "reduce motion" and load the page again. The video must show its picture and must not start.
