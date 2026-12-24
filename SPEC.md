# YouMeant: product spec, version 0.4

## Goal
Many people use AI to make things, but they do not know the expert words.
They write a vague prompt. The AI guesses, and the result does not improve.
YouMeant finds what the person means and turns the vague prompt into a clear one.
The person sees what their prompt lacked, so they write a better prompt next time.

**The rule for each feature:** it must make the person's prompt clearer.
If it only makes the AI's design better, it is not part of YouMeant.

## User
The user makes something with AI and has no training in that field.
Version 0.4 supports web pages and videos. The new words in this version are for web pages.

## Words in this spec
- **First prompt**: the text that the user wrote.
- **Better prompt**: the clear text that YouMeant shows to the user.
- **Expert word**: a word from the word pack, such as "padding".

## When YouMeant starts
YouMeant starts in two cases:
1. **A result feels wrong.** Example: "This page doesn't look good, fix it."
2. **A request for new work is vague.** Example: "Build me a sign-in page."

YouMeant does not start if:
- the first prompt already names the place and the exact change
- the user says that they want no questions

## How it works
1. The user writes the first prompt to their AI.
2. The AI calls `get_words`. It gets the expert words, the user's earlier words and the steps.
3. The AI looks at the real work. It does not ask about things that it can see there.
4. The AI calls `ask_meaning` with one to three short questions. The user answers them in one form.
5. The AI writes the better prompt from the answers and calls `show_prompt`.
6. The browser opens and shows the first prompt next to the better prompt.
7. The user reads it, edits it if necessary, and clicks "Use this prompt".
8. The AI calls `get_prompt` and follows the approved prompt only.
9. YouMeant saves the user's first prompt and the expert words.

The AI changes nothing in the work before step 8.
The user's own AI does the thinking. YouMeant needs no API key.

## Example 1: a result feels wrong

**First prompt:** "This page doesn't look good, fix it."

**Questions:**
1. Which part feels wrong?
   - The top of the leads page
   - The lead cards
   - The filters above the list
2. What is wrong with that part?
   - The text is too close to the edge of its box (padding)
   - The boxes are too close to each other (margin)
   - The most urgent leads are not first (priority order)
3. What must stay the same?
   - The colors
   - The colors and the order
   - Nothing. You can change everything

**Better prompt:** "On the leads page, add more padding inside the lead cards, so the text does not touch the edges.
Keep the colors and the order of the list. Do not change other parts."

**What your prompt lacked:**
- The place: the lead cards on the leads page
- The exact problem: the space inside the cards
- What must stay: the colors and the order

## Example 2: new work

**First prompt:** "Build me a sign-in page."

**Questions:**
1. What must people be able to do there?
   - Only sign in
   - Sign in, and get a new password if they forget it (password reset)
2. When must the page check what people type?
   - When they leave a field (inline validation)
   - Only when they press the button (validation)
3. What must people see if the password is wrong?
   - A message next to the field that says what to do (error state)
   - One message at the top of the form (error state)

**Better prompt:** "Build a sign-in page with an email field and a password field.
Add a password reset link, so people can get a new password by email.
Use inline validation: check the email when the user leaves the field.
Add an error state for a wrong password: show a message next to the field that says what to do."

## Features: five MCP tools

| Tool | Input | Output |
|---|---|---|
| `get_words` | field | the word pack, the user's earlier words, and the steps for the AI |
| `ask_meaning` | field, first prompt, one to three questions | the user's answers, or the next step |
| `show_prompt` | field, first prompt, better prompt, expert words, what was missing | an id and a link; the page opens in the browser |
| `get_prompt` | id | the approved prompt, the user's correction, or "waiting" |
| `my_words` | none | all words that the user has learned |

### Rules for the questions
- Each question has two or three answers. YouMeant adds "I am not sure" and "None of these" to each question.
- The questions and the answers use plain words. An expert word is always in parentheses after the plain words.
- At least one answer in the form has an expert word.
- Each expert word is in the word pack. YouMeant refuses other words and tells the AI which words it can use.
- For a result that feels wrong, the questions cover the place, the problem and what must stay.
- One problem answer is about the use of the page, such as the order or missing information.
- For new work, the questions cover what people must do there and what happens when something goes wrong.
- The form has one text field: "Anything to add? Use your own words."
- If the AI app has no forms, the AI asks the same questions in the chat.

### If the user does not know the answer
| The user's answer | What happens |
|---|---|
| "I am not sure" to some questions | The better prompt says: "I am not sure about [topic]. Give me two options before you change it." |
| "I am not sure" to all questions | The AI asks one easier round, with an example in each answer. It does not ask a third round. |
| "None of these", with own words | The AI uses the user's own words. |
| "None of these" to all questions, without own words | The AI asks one plain question in the chat: "What did you try to do when it felt wrong?" |
| The user closes the form | The AI changes nothing and asks in the chat what the user wants. The answer goes into a better prompt. |

### Rules for the better prompt
- It has the place, the exact change in expert words, and what must stay the same.
- After each expert word, it says in plain words what the user will see.
- It contains only things that the user said or chose, or that the AI saw in the real work.
- If the AI must assume something, it writes a line that starts with "I assume".
- It has 1,000 characters or fewer.
- It contains each expert word that the page explains. If a word is not there, YouMeant returns an error to the AI.

### What was missing
- The AI gives one to three short lines. Each line names one thing that the first prompt lacked.
- Each line starts with the kind of thing, such as "The place:" or "The exact problem:".
- The lines describe the prompt. They do not judge the user.

## Screens

### 1. Your better prompt
The page has these parts, from top to bottom:
1. The title: "Is this what you mean?"
2. Two boxes, side by side. On a narrow screen, "You wrote" is above "A clearer way to say it".
   - "You wrote": the first prompt. The user cannot edit it.
   - "A clearer way to say it": the better prompt. The user can edit it.
3. The buttons "Use this prompt" (the main button), "Copy" and "This is not what I mean".
4. "What your prompt lacked": the one to three lines.
5. "New words for you": each expert word, its meaning, and a sentence to use next time.

"This is not what I mean" opens a text field: "What did you mean? Use your own words."
The user must write something before they can send it. The AI then makes a new better prompt.

If the better prompt is empty, "Use this prompt" does nothing and the page shows: "Write what you want first."

### 2. Done
- After "Use this prompt": "Your AI has your prompt. Go back to it."
- After "This is not what I mean": "Thanks. Your AI will try again. Go back to it."

### 3. Closed link
A sentence tells the user to go back to their AI.

"Copy" lets the user paste the better prompt into a different AI. "Copy" does not close the page.

## Word packs
The format does not change: the word, its meaning, what people say, and what to tell the AI.
The web pack keeps its 17 words from version 0.2 and "priority order" from version 0.3. It gets these nine words:

| Word | Meaning |
|---|---|
| validation | The page checks what people type and stops wrong answers. |
| inline validation | The page checks each field when people leave it, not only at the end. |
| error state | What people see when something goes wrong, and what they can do next. |
| loading state | What people see while they wait, so they know that the page works. |
| success message | A clear sign that the action worked. |
| disabled state | A button looks inactive when people cannot use it yet. |
| required field | A field that people must fill in. The page marks it. |
| password reset | A way to get a new password by email. |
| responsive layout | The page changes its arrangement to fit a phone, a tablet or a computer. |

The video pack does not change.

## Saved data
- YouMeant saves one entry when the user clicks "Use this prompt".
- The entry has the date, the field, the first prompt and the expert words.
- It has only the expert words that are still in the approved prompt.
- YouMeant saves nothing for a closed form or for "This is not what I mean".
- The file is `~/.youmeant/taste.json`. YouMeant can still read entries from versions 0.2 and 0.3.

## Safety
- The page is available only on the user's computer. The link contains a random key.
- The page shows all text as plain text. It never runs text as code.
- The prompt and the saved data stay on the user's computer. The user's own AI also sees the prompt.

## Changes from version 0.2
- `show_prompt` and `get_prompt` replace `show_choices` and `get_choice`.
- `ask_meaning` asks up to three questions, not one.
- The pictures of version 0.3 are on the branch `better-choices`. They are not part of this version.

## Not in version 0.4
- Pictures and design versions
- New fields, such as writing, images and app logic
- Questions before the AI reads the prompt. The AI reads it first, and then it asks.
- More than one answer to one question. The user can add more in their own words.
- A score for the user's prompt
- Accounts, a website and team sharing

## How to test

### Automatic tests
Run `python -m pytest test_server.py`. The tests must show that:
1. A form with one, two or three questions returns all answers. A form with zero or four questions gets a clear error.
2. An unknown expert word gets a clear error, and the user sees no question.
3. "I am not sure", "None of these" and a closed form never return an instruction to change the work.
4. An app without forms gets the same questions as text.
5. `show_prompt` refuses a better prompt that is too long or that lacks one of its expert words.
6. `get_prompt` returns the text with the user's edits, not the first version.
7. A correction returns the user's words and saves nothing.
8. An approved prompt saves only the expert words that are still in the text.
9. HTML in a prompt appears as text and does not run.
10. `my_words` also reads entries from version 0.2.
11. Each word in each pack has all four parts and appears only once.

### Manual test: a result feels wrong
1. Open a project with a web page. Tell the AI: "This page doesn't look good, fix it."
2. The AI must ask one to three questions before it changes a file.
3. Answer the questions. The browser must show both prompts, what was missing and the new words.
4. Change one word in the better prompt. Click "Use this prompt".
5. The AI must do what the edited prompt says, and nothing more.

### Manual test: new work
1. Tell the AI: "Build me a sign-in page."
2. The questions must be about use and errors, not only about colors.
3. The better prompt must contain at least one of the new words.

### Manual test: a clear request
1. Tell the AI: "On the leads page, change the padding of the cards to 24 pixels."
2. The AI must do the work and ask no questions.

## Proof of value
Test with five people who do not know design words. Each person uses their own vague prompt.
Version 0.4 is a success if at least four people:
- say that the better prompt is what they meant, after two rounds or fewer
- finish the questions and the approval in less than two minutes
- can explain one new word one day later
- write a second prompt, without help, that names the place and the exact problem
