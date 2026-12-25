# YouMeant plugin: spec, version 0.7

## Goal
A person installs YouMeant from the plugin store of their AI tool.
The plugin starts the same local server as the web page does. The answers stay on the user's computer.

## Decisions
- The plugin folder is the root of this repository. It uses the README and the license that exist.
- Each tool starts YouMeant with the command from `WEB-SPEC.md`:

```
uvx --from git+https://github.com/Divyam-2308/YouMeant youmeant
```

- The plugin has no skills, hooks or agents. The server already tells the AI when to start.
- The user must have uv and git. The plugin does not install them.

## Files

| File | Who reads it | Contents |
|---|---|---|
| `plugin.json` | OpenAI, Cursor, VS Code | name, version and links in the open Agent Plugins format, and the listing text for OpenAI |
| `mcp.json` | OpenAI, Cursor, VS Code, Claude | the start command |
| `.claude-plugin/plugin.json` | Claude | name, version and links. It points to `mcp.json` |
| `.claude-plugin/marketplace.json` | Claude Code, VS Code | a list with one plugin, so people can install from GitHub without a store |
| `.antigravity-plugin/plugin.json` | Antigravity | name, version, icon and example prompts for the Antigravity store |
| `mcp_config.json` | Antigravity | the start command |
| `assets/icon.png` | all stores | the icon of the web page, 512 by 512 pixels |

One package serves all four stores, but one manifest cannot:
- Claude does not read the Agent Plugins manifest.
- Antigravity reads it only behind a setting. Its store also needs an icon and a display name, and the open format has no field for them.

## Change in server.py
Each tool gets a title and three hints. Claude and OpenAI require them. The behavior of the tools does not change.

| Tool | Title | Read-only | Destructive | Open world |
|---|---|---|---|---|
| `get_words` | Get earlier words | yes | no | no |
| `ask_meaning` | Ask what you mean | no | yes | no |
| `my_words` | List my words | yes | no | no |

`ask_meaning` is destructive because it removes saved words after the user says that the meaning was wrong.

## Not in this version
- Submission to a store, a package on PyPI, and a privacy policy page
- A copy of the server inside the plugin. See "Problems to solve before submission".

## How to test
1. Run `python -m pytest`. `test_plugin.py` checks that:
   - each MCP file starts the command above
   - each manifest has the name `youmeant` and the version from `pyproject.toml`
   - each path in a manifest leads to a file, and the icon is a square PNG of 512 pixels or more
   - each tool has the title and the hints from the table above
2. Run `claude plugin validate . --strict --profile directory`. It must pass.
3. Run `agy plugin validate .`. It must pass.
   With `--strict` it must show two warnings only: Antigravity ignores `plugin.json` and `mcp.json`. The Antigravity docs expect them.
4. Install the plugin in Claude Code with a temporary settings folder. The list of plugins must show it as enabled.
5. Start the command over MCP. It must list three tools.

## Problems to solve before submission

| Store | Problem | What solves it |
|---|---|---|
| Claude | The store blocks `uvx` with a Git address. The local validator does not show this. | Put the server and a `uv.lock` in a separate plugin folder, and start it with `uv run --frozen` |
| Claude | The checklist allows packages from PyPI for an organization with Verified status. YouMeant needs such packages. | The owner asks for Verified status. It needs a paid plan and a proven domain |
| Claude | The policy forbids software that stores conversation content to build user profiles. YouMeant saves first prompts and uses them later. | The owner asks Anthropic, or YouMeant stops saving the prompts |
| OpenAI | Local servers are only for approved partners. | An OpenAI representative approves the organization |
| OpenAI | The package must contain the server and its libraries. | The same separate plugin folder, with the libraries inside |
| Antigravity | The form is for partners. The docs do not say who can become one. | The owner sends the form and waits |
| Cursor | None found in the docs. | |

## What only the owner can do

First, for all stores: merge this branch to `main`. The stores and the install links read GitHub.

### Claude
1. Solve the three problems above.
2. Use a paid plan: Pro, Max, Ultra, Team or Enterprise.
3. Connect the GitHub account at claude.ai. It must have push access to this repository.
4. Open https://claude.ai/directory/manage and select "Submit new", then "Plugin bundle".
5. Enter the repository and select "Validate".
6. Answer the questions about data. YouMeant stores the user's words on their computer and sends nothing.
7. Check the contact email, and accept the four statements and the directory terms.
8. Give the URL of a privacy policy. The policy asks for it if software collects user data.
9. After the checks pass, select "Publish".

The icon is ready. The first submission fixes the icon of the listing.

### OpenAI (ChatGPT and Codex)
1. Ask an OpenAI representative to approve the organization for local MCP plugins. Send the organization ID. Do nothing else before they agree.
2. Verify your identity, or the identity of your business, at https://platform.openai.com/settings/organization/general.
3. Publish a privacy policy and terms of service. Add `privacyPolicyURL` and `termsOfServiceURL` to `plugin.json`.
4. Make a ZIP file of the plugin. Upload it at https://platform.openai.com/plugins with the choice "Skills only".
5. If the form asks for them, add five positive tests, three negative tests and a video.

### Cursor
1. Sign in at https://cursor.com/marketplace/publish. The page asks for a publisher application.
2. Send the link of this repository. A person reviews it.

The docs do not name a paid plan, an identity check or a privacy policy. The form is visible only after sign-in, so it can ask for more.
The Cursor docs now move to docs.grok.com and use the name Grok Build. The address of the form is still at cursor.com.

### Antigravity
1. Fill in the partner form: https://forms.gle/2EX5RFYPoJe1UgxR9.
2. Wait for an answer from Google.

The name, icon, example prompts and README are ready. The docs do not name a paid plan or an identity check.

## Install without a store
After the merge to `main`, these work without a review:

| Tool | How |
|---|---|
| Claude Code | `/plugin install youmeant --marketplace Divyam-2308/YouMeant` |
| VS Code | `vscode://chat-plugin/install?source=Divyam-2308%2FYouMeant&plugin=youmeant` |

VS Code asks which agent gets the plugin, and then asks the user to confirm. The setting `chat.plugins.enabled` must be on, and it is on by default.
For a web page, use the form `https://vscode.dev/redirect?url=` with the encoded link.
