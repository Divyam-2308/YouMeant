# YouMeant: product spec, version 0.5

## Goal
Many people use AI to make things, but they do not know the expert words.
They write a vague prompt. The AI guesses, and the result does not improve.
YouMeant finds what the person means and gives the AI a clear prompt.
The person learns the expert word at the moment when they need it.

**Rule 1:** each feature must make the person's prompt clearer.
**Rule 2:** each feature must keep the person's effort low. The person never leaves their AI app.

## User
The user makes something with AI and has no training in that field.
Version 0.5 supports web pages and videos.

## Words in this spec
- **First prompt**: the text that the user wrote.
- **Clear prompt**: the text that YouMeant makes from the user's answers.
- **Expert word**: a word from the word pack, such as "padding".
- **Note**: the short text in the chat that shows the clear prompt and the new word.

## What changes for the user

| | Version 0.4 | Version 0.5 |
|---|---|---|
| Questions | One to three | One or two |
| Browser page | Yes | No |
| Approval of the clear prompt | Yes | No. The AI starts after the answers |
| Where the user learns | On the browser page | In the note in the chat |

## When YouMeant starts
YouMeant starts by itself. The user does not type its name. It starts in two cases:
1. **A result feels wrong.** Example: "This page doesn't look good, fix it."
2. **A request for new work is vague.** Example: "Build me a sign-in page."

YouMeant does not start if:
- the first prompt already names the place and the exact change
- the user says that they want no questions

## How it works
1. The user writes the first prompt to their AI.
2. The AI calls `get_words` and looks at the real work.
3. The AI calls `ask_meaning` with one or two questions. The user clicks the answers in one form.
4. YouMeant makes the clear prompt from the answers. It saves the expert words.
5. The AI starts the work in the same turn. It follows the clear prompt only.
6. The final message of the AI starts with the note.

The AI changes nothing in the work before step 5.
The user's own AI does the thinking. YouMeant needs no API key.

## Example 1: a result feels wrong

**First prompt:** "This page doesn't look good, fix it."

**Form:**
1. What is wrong with the leads page?
   - Text is too close to the card edge (padding)
   - Cards are too close together (margin)
   - Urgent leads are not first (priority order)
   - I am not sure
   - None of these
2. What must stay the same?
   - The colors
   - The colors and the order of the list
   - I am not sure
   - None of these
3. Anything to add? (optional)

**Note in the chat:**

> **I understood:** Change only this on the leads page. Add more padding inside the lead cards, so the text does not touch the edges. Keep the colors and the order of the list.
>
> **New word:** padding. The space inside a box, between its edge and its content.
>
> **Next time, add:** the place and the exact problem.

The AI writes its summary of the work after the note.

## Example 2: new work

**First prompt:** "Build me a sign-in page."

**Form:**
1. What must people be able to do there?
   - Only sign in with email and password
   - Sign in or reset a password (password reset)
2. What must people see if the password is wrong?
   - A message next to the field (error state)
   - One message at the top (error state)

Each question also has "I am not sure" and "None of these".

**Note in the chat:**

> **I understood:** Build a sign-in page with an email field and a password field. Add a password reset link, so people can get a new password by email. Add an error state: show a message next to the field that says what to do.
>
> **New words:** password reset. A way to get a new password by email. · error state. What people see when something goes wrong, and what they can do next.
>
> **Next time, add:** what people can do there, and what happens when something goes wrong.

## Features: three MCP tools

| Tool | Input | Output |
|---|---|---|
| `get_words` | field | the word pack, the user's earlier words, and the steps for the AI |
| `ask_meaning` | see the next table | the clear prompt and the note, or the next step |
| `my_words` | none | all words that the user has learned |

### Input of `ask_meaning`

| Input | Meaning |
|---|---|
| `field` | "web" or "video" |
| `said` | the first prompt, exactly as the user wrote it |
| `start` | the first sentence of the clear prompt. Example: "Change only this on the leads page." |
| `questions` | one or two questions. Each question has a topic and two or three answers |
| `missing` | one short line for "Next time, add" |
| `chat_answers` | optional: the answers that the user gave in the chat, if the app has no form |
| `wrong_before` | optional: true if the user said that the last note was wrong |

Each answer has three parts:
- a plain text that the user reads
- an expert word, if there is one
- one sentence for the clear prompt

### Rules for the questions
- The first question finds the problem, or what people must do in the new work.
- The AI asks a second question only if its answer changes the work.
- YouMeant adds "I am not sure", "None of these" and one optional text field.
- The questions and the answers use plain words. The expert word is in parentheses after the plain words.
- At least one answer in the form has an expert word from the word pack.
- An answer with its expert word has 45 characters or fewer. A question has 60 or fewer.
  The form in the Claude app cuts off longer text.
- The form shows the start of a long first prompt only.
- For a result that feels wrong, one answer is about use, such as the order or missing information.
- The user sees two forms or fewer for one first prompt.

### Rules for the clear prompt
YouMeant puts the clear prompt together in this order:
1. The `start` sentence.
2. The sentence of each answer that the user picked.
3. For "I am not sure": "I am not sure about [topic]. Give me two options before you change it."
4. The user's own words, if there are any: "I also want to say: ..."

- Each sentence is complete and names its place, so it is clear without the question.
- A sentence with an expert word also says in plain words what the user will see.
- YouMeant refuses a sentence that does not contain the expert word of its answer.
- `start` contains only things that the user said or that the AI saw in the real work.
- Each sentence has 300 characters or fewer.

### Rules for the note
- YouMeant writes the note. The AI shows it without changes, at the start of its final message.
- The note is not shown before the work. In tests, the AI skipped a note at that point in all runs.
- "New word" shows only the words that the user picked and did not learn before.
- If there are no new words, the note does not have that part.
- "Next time, add" is one line. It describes the prompt and does not judge the user.

### If the user does not know the answer

| The user's answer | What happens |
|---|---|
| "I am not sure" to one of two questions | The clear prompt asks the AI for two options for that topic. |
| "I am not sure" to all questions | The AI asks one easier form, with an example in each answer. |
| "I am not sure" to all questions again | The AI shows two options in the chat and waits. It changes nothing. |
| "None of these", with own words | The clear prompt uses the user's own words. |
| "None of these" to all questions, without own words | The AI asks in the chat: "What did you try to do when it felt wrong?" For new work: "What must people be able to do there?" |
| The user closes the form | The AI changes nothing and asks in the chat what the user wants. |

If the clear prompt asks for two options, the AI does the clear part first. It then shows the options and waits.

### If the AI app has no form
1. The AI shows the same questions in the chat and waits.
2. The user answers in the chat.
3. The AI calls `ask_meaning` again with `chat_answers`. YouMeant returns the clear prompt and the note.

The AI must never fill in `chat_answers` with its own guess.

### If the note is wrong
1. The user stops the AI, or says what is wrong in their own words.
2. The AI undoes only the changes that it made for the wrong meaning.
3. The AI calls `ask_meaning` with `wrong_before`. YouMeant removes the entry that it saved for that note, if there is one.
4. The user sees one new form. This form does not count toward the limit of two forms.

## Word packs
The format and the words do not change from version 0.4.

## Saved data
- YouMeant saves one entry when it makes a clear prompt.
- The entry has the date, the field, the first prompt and the expert words of the picked answers.
- YouMeant saves nothing for a closed form, or if all answers are "I am not sure" or "None of these".
- The file is `~/.youmeant/taste.json`. YouMeant can still read entries from versions 0.2 to 0.4.

## Safety
- YouMeant opens no page and starts no web server.
- The saved data stays on the user's computer. The user's own AI also sees the prompt.
- Answers in the form are not permission to delete data, publish, send messages or spend money.
  The AI asks first for these actions, as it always does.

## Changes from version 0.4
- The browser page, the local web server, `show_prompt` and `get_prompt` are gone.
- `ask_meaning` returns the clear prompt and the note.
- Version 0.4 stays in the git history as commit `863f567`.

## Not in version 0.5
- An easier installation, such as a Claude Code plugin. This is the plan for version 0.6.
- A browser extension for website builders
- A website
- Pictures and design versions
- New fields, such as writing, images and app logic
- More than one answer to one question. The user can add more in their own words.
- Accounts and team sharing

## How to test

### Automatic tests
Run `python -m pytest test_server.py`. The tests must show that:
1. A form with one or two questions returns the clear prompt in the correct order.
2. A form with zero or three questions gets a clear error, and the user sees no form.
3. An unknown expert word gets a clear error, and the user sees no form.
4. A sentence that lacks its expert word gets a clear error, and the user sees no form.
5. "I am not sure" to one question puts the line about two options in the clear prompt.
6. The user's own words are in the clear prompt without changes.
7. A closed form, or no useful answer, returns no clear prompt and saves nothing.
8. The note has the clear prompt, each new word with its meaning, the "Next time, add" line and a place for the summary.
9. A word that the user learned before is not in the note as a new word.
10. An app without forms gets the questions as text. `chat_answers` then gives the same result as the form.
11. An answer in `chat_answers` that is not in the questions gets a clear error.
12. `wrong_before` removes only the entry of the wrong note. It never removes an older entry.
13. `my_words` also reads entries from versions 0.2 to 0.4.
14. The server has three tools only.
15. An answer that is too long gets a clear error, and the user sees no form.

### Manual test 1: does it start by itself?
1. Start a new session for each prompt. Do not write the word "YouMeant".
2. Use five vague prompts and five clear prompts.
3. YouMeant must start for at least four vague prompts. It must not start for a clear prompt.

### Manual test 2: the full path in the Claude app
1. Open a project with a web page. Write: "This page doesn't look good, fix it."
2. A form must open in the app. Click the answers.
3. The final message must start with the note.
4. The AI must make the change without another question, and change nothing else.
5. No browser page opens.

### Manual test 3: the note is wrong
1. Repeat test 2 and write: "No, I mean the order of the list."
2. The AI must undo its change and show one new form.
3. Ask: "What words did I learn?" The wrong word must not be in the answer.

## Proof of value
Test with five people who do not know design words. Each person uses their own project.
For each person, make one result from the first prompt and one from the clear prompt.
Do not tell the person which result is which.

Version 0.5 is a success if at least four people:
- need 30 seconds or less from the form to the start of the work
- use three clicks or fewer and do not have to type
- prefer the result from the clear prompt
- want to use YouMeant again
- can explain one new word one day later
