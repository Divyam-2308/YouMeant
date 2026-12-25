# YouMeant: product spec, version 0.6

## Goal
Many people use AI, but they do not know the expert words of the field that they work in.
They write a vague prompt. The AI guesses, and the result does not improve.
YouMeant finds what the person means and gives the AI a clear prompt.
The person learns the expert word at the moment when they need it.

**Rule 1:** each feature must make the person's prompt clearer.
**Rule 2:** each feature must keep the person's effort low. The person never leaves their AI app.
**Rule 3:** YouMeant works in every field. No feature is for one field only.

## User
Anyone who uses AI and does not know the expert words for their task.
Examples: a person who builds an app, cleans a spreadsheet, writes an email, edits a video or plans a business.

## What changes

| | Version 0.5 | Version 0.6 |
|---|---|---|
| Fields | Web pages and videos | Every field |
| Expert words | A fixed list in two files | The user's AI gives the word and its meaning |
| When it starts | A page or a video, and a vague request | Any vague request |

The flow for the user does not change: click the answers, get the result, and read the note.

**Why there is no fixed list:** a list can never cover every field. The user's AI already knows the words.
YouMeant makes sure that the AI asks, uses the word and teaches it.

## Words in this spec
- **First prompt**: the text that the user wrote.
- **Clear prompt**: the text that YouMeant makes from the user's answers.
- **Expert word**: a term that people in the field really use, such as "false positive".
- **Note**: the start of the AI's final message. It shows the clear prompt and the new word.

## When YouMeant starts
YouMeant starts by itself, at any point in a chat. It starts only if all three are true:
1. The AI can only guess the meaning. The prompt, the chat and the project do not say it. A good guess is not enough.
2. The possible meanings lead to clearly different results.
3. The user describes a feeling, a wish or a goal, and does not name the exact thing.
   Or the user asks for new work without the details that decide the result. Example: "Build me a sign-in page."

YouMeant does not start if:
- the request already says what to do and where
- the user reports a bug that the AI can investigate
- the user asks a question and wants an answer, not work
- the request is a routine step, such as commit, push, run or test
- the user answers a question from the AI, or picks an option that the AI gave
- the user says that they want no questions

If the AI is not sure, it does not start YouMeant. Too many questions are worse than one missed question.

## How it works
1. The user writes a vague prompt to their AI.
2. The AI calls `get_words`. It gets the steps and the words that the user learned before.
3. The AI looks at the real work. It does not ask about things that it can see there.
4. The AI calls `ask_meaning` with one or two questions. The user clicks the answers in one form.
5. YouMeant makes the clear prompt from the answers. It saves the expert words.
6. The AI does the work. It follows the clear prompt only.
7. The final message of the AI starts with the note.

The AI changes nothing in the work before step 6.
The user's own AI does the thinking. YouMeant needs no API key.

## Example 1: app logic

**First prompt:** "The app should check if a business website is outdated."

**Form:**
1. How should the app decide?
   - One clear sign is enough (rule)
   - Points for many signs (scoring)
2. Which mistake is worse?
   - Calling a good site outdated (false positive)
   - Missing an outdated site (false negative)

**Note:**

> **I understood:** Build the check that decides if a business website is outdated. Use scoring: give points for each sign, and call the site outdated above a set total. Avoid false positives: if the result is not clear, do not call the site outdated.
>
> **New words:** scoring. Each sign gives points, and the total decides. · false positive. The check says yes, but the true answer is no.
>
> **Next time, add:** how the app should decide, and which mistake is worse.

## Example 2: writing

**First prompt:** "This email sounds weird, fix it."

**Form:**
1. What feels weird in the email?
   - It sounds too stiff (tone)
   - The next step is not clear (call to action)
   - The main point comes too late (structure)

**Note:**

> **I understood:** Change only this in the email to the customer. Make the tone warmer, so it sounds like one person who writes to another.
>
> **New word:** tone. The feeling that the words give, such as friendly, formal or cold.
>
> **Next time, add:** what feels wrong and how it should feel.

## Example 3: a spreadsheet

**First prompt:** "My customer sheet is a mess."

**Form:**
1. What makes the sheet hard to use?
   - The same customer is there twice (duplicates)
   - Dates are written in many ways (date format)
   - I cannot see the totals (pivot table)

Each question also has "I am not sure" and "None of these". Each form has one optional text field.
The form shows only the start of a long first prompt.

## Features: three MCP tools

| Tool | Input | Output |
|---|---|---|
| `get_words` | none | the steps for the AI, and the last 20 entries that have a word |
| `ask_meaning` | see the next table | the clear prompt and the template for the final message, or the next step |
| `my_words` | none | all words that the user has learned, with their meanings |

### Input of `ask_meaning`

| Input | Meaning |
|---|---|
| `said` | the first prompt, exactly as the user wrote it |
| `start` | the first sentence of the clear prompt |
| `questions` | one or two questions. Each question has a topic and two or three answers |
| `missing` | one short line for "Next time, add" |
| `chat_answers` | optional: the answers that the user gave in the chat, if the app has no form |
| `wrong_before` | optional: true if the user said that the AI understood them wrong |

The input `field` from version 0.5 is gone.

Each answer has these parts:
- a plain text that the user reads
- an expert word, if there is one
- the meaning of the expert word
- one sentence for the clear prompt

### Rules for the expert word
- It is a term that people in the field really use. The AI does not invent a word.
- It helps the user with any AI. It is not the name of a product, a file or a function.
- The AI uses the most common word if there is more than one.
- The meaning has 120 characters or fewer, in plain words, without other expert words.
- YouMeant refuses an expert word that has no meaning.
- The sentence can use another form of the word, such as "duplicate" for "duplicates". Languages without spaces, such as Chinese, also work.
- At least one answer in the form has an expert word.

### Rules for the questions
- The first question finds the problem, or what the result must do.
- The AI asks a second question only if its answer changes the work.
  Examples: what must stay the same, who the result is for, or which mistake is worse.
- The answers are different in kind. They are not three versions of the same idea.
- The questions and the answers use plain words. The expert word is in parentheses after the plain words.
- An answer with its expert word has 45 characters or fewer. A question has 60 or fewer.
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
| "None of these" to the first question, without own words | The same as the next row. The main problem is still unknown. |
| "None of these" to all questions, without own words | The AI asks in the chat: "What did you want to get, and what did you get?" |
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
3. The AI calls `ask_meaning` with `wrong_before`. YouMeant removes the words that it saved for that note. It never changes an older entry.
4. The user sees one new form. This form does not count toward the limit of two forms.

## Saved data
- YouMeant saves one entry when it makes a clear prompt. If the user picked no expert word, the entry has no words.
- If the file is damaged, the AI gets a clear error before the user sees a form. YouMeant does not overwrite the file.
- One entry has the date, the first prompt, and each expert word with its meaning.
- A word is new if the user did not learn it before. Capital letters make no difference.
- The file is `~/.youmeant/taste.json`. YouMeant can still read entries from versions 0.2 to 0.5.
- Old entries have no meanings. `my_words` shows these words without a meaning.

## Safety
- YouMeant opens no page and starts no web server.
- Answers in the form are not permission to delete data, publish, send messages or spend money.
  The AI asks first for these actions, as it always does.
- The saved data stays on the user's computer. The user's own AI also sees the prompt.
- `get_words` gives the user's last 20 first prompts, from all their projects, to the user's own AI.
- YouMeant does not check that a meaning is correct. It depends on the user's AI.

## Changes from version 0.5
- The word packs and the input `field` are gone. Each answer brings its expert word and the meaning.
- The start rules and the steps for the AI are for every field.
- Version 0.5 stays in the git history as commit `c4d66f0`.

## Not in version 0.6
- An easier installation. This is the plan for version 0.7.
- AI apps that cannot connect to a local MCP server
- A fixed list of words or fields
- Two meanings for the same word, such as "margin" in design and in business
- Pictures, accounts, a website and team sharing

## How to test

### Automatic tests
Run `python -m pytest test_server.py`. They cover the questions, the clear prompt, the note, the saved data and wrong input.
For version 0.6, they must also show that:
1. A word from any field works, and its meaning is in the note.
2. An expert word without a meaning gets a clear error, and the user sees no form.
3. A meaning that is too long gets a clear error, and the user sees no form.
4. A word that the user learned before is not new, also with other capital letters.
5. `my_words` shows new words with meanings and old words without them.
6. The server starts without the folder `words/`.

### Test with a real AI
Use a new chat for each prompt, and do not write the word "YouMeant".

| Group | Prompts | Success |
|---|---|---|
| Vague, from ten different fields | 10 | YouMeant starts for at least 8 |
| Clear requests, bugs, questions and routine steps | 10 | YouMeant starts for 1 or fewer |
| Vague, in the middle of a chat | 3 | YouMeant starts for at least 2 |

- The ten fields: app logic, web page, writing, spreadsheet, video, image, automation, business plan, study, presentation.
- Use real prompts from the user's own chats where possible.
- For three fields, do the full path. The final message must start with the note.
- For each expert word, check that it is a real term and that the meaning is correct.

### Manual test
1. Start a new chat in a real project. Write a vague prompt that is not about a page or a video.
2. The form must open. Each answer must be completely readable.
3. The final message must start with the note.
4. Say that the note is wrong. The AI must undo only that change and ask again.

## Proof of value
Test with five people from five different fields. Each person uses their own work.
Make one result from each prompt: the first prompt and the clear prompt. Do not say which result is which.
Version 0.6 is a success if at least four people:
- use three clicks or fewer, need 30 seconds or less, and do not have to type
- prefer the result from the clear prompt
- can explain one new word one day later
- want to use YouMeant again
