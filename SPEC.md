# YouMeant: product spec, version 0.10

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

| | Version 0.7 | Version 0.8 |
|---|---|---|
| When it starts | The words of the user are vague | A wrong guess can surprise the user |
| Who decides | The AI, in its head | The AI writes down the surprise. YouMeant compares it with a fixed rule |
| Tools | Three | Four |

The flow for the user does not change: click the answers, get the result, and read the note.

**Why there is no fixed list:** a list can never cover every field. The user's AI already knows the words.
YouMeant makes sure that the AI asks, uses the word and teaches it.

## Words in this spec
- **First prompt**: the text that the user wrote.
- **Clear prompt**: the text that YouMeant makes from the user's answers.
- **Expert word**: a term that people in the field really use, such as "false positive".
- **Note**: the start of the AI's final message. It shows the request, the clear prompt, the assumptions and the new word.
- **Box**: a Markdown code block. Most AI apps show a copy button on it.
- **Assumption**: a choice by the AI that the user did not say. See "Rules for the assumption line".

## When YouMeant starts
YouMeant starts by itself, at any point in a chat and in any field.
There is one check for every request. There is no list of phrases, signs or fields.
YouMeant asks only if a wrong guess costs the user more than one question.
It looks at what can go wrong: what could make the user say "That is not what I meant"?

### The chat decides first
- The AI reads each request with the whole chat.
- A meaning that the chat already shows is not a surprise, and the AI does not ask about it.
  Examples: what "this" points to, a short form, or an earlier decision.
- Each question and answer is about the work that the chat is on now.
- YouMeant cannot read the chat. It gets only what the AI writes in the tool inputs.

**Why:** users reported questions about words that their long chat already explained.

### The check: `check_request`
The AI calls this tool before it creates or rewrites something, or gives a plan or a recommendation.
It calls the tool after it reads the chat and looks at the real work. The user has to do nothing.
It does this for each new request, also in the middle of a chat and in any language.

| Input | Meaning |
|---|---|
| `my_result` | what the user gets if the AI follows its own reading |
| `surprise` | the most likely reason why the user would say "That is not what I meant" |
| `others` | a number from 0 to 10. Ten careful people get the same words, files and chat. How many of them make the other result? |
| `small_edit` | true only if the work changes one value in one place, such as one size, one name or one date |
| `similar` | the thing that the user already has and that does a part of the same job. Empty if there is none. |

The AI looks for the surprise in this order:
1. The same words also mean a different result.
2. The AI decided something important for the user.
3. Something will not work or will be missing, and the user does not know it.

What the AI plans to tell the user only at the end is also a surprise.

**Output:** YouMeant decides with a fixed rule.

| `others` | `small_edit` | Result |
|---|---|---|
| 2 or more | false | `ask`: the AI starts YouMeant. One question is about the surprise. |
| any number, and `similar` has a name | false | `ask`: one question is "add to it, or make a separate one?" |
| All other cases | | `work`: the AI does the work and does not ask. |

- `others` is 0 if the user, the chat or a file already decides the point.
- That the AI finds its own reading more likely does not make `others` 0.
- `small_edit` is about the size of the work. It is not about how easy a correction is.
- `small_edit` is true only if the work changes one value in one place.
- The answers are numbers and yes or no. For this reason, the check works in every language.
- The tool saves nothing.

### Load the check at the start
Some AI apps hide a tool until the AI searches for it. Then the AI sees only the tool name and the server instructions.

- `check_request` sets `anthropic/alwaysLoad`.
- The AI then sees the tool and its inputs in each chat.
- The other three tools stay hidden until the AI needs them.
- Only an app that reads this key does this. Claude Code reads it.

**Why:** in tests, the AI skipped the check for four requests, and never searched for the tool. Four other runs called it with wrong input first.

### Add to it, or make a separate one?
Sometimes the user asks for something new, but already has something that does a similar job.
Then the AI must not decide alone where the new thing belongs.

- The AI writes the name of the existing thing in `similar`. YouMeant then tells the AI to ask.
- One of the questions is: add to the existing thing, or make a separate one?
- The question or an answer names the existing thing, in words that the user knows.
- The AI does not ask this if the user already said where the new thing belongs.
- The AI does not ask this for a change to one existing thing.
- The rule applies in every field: a tool, a sheet, a document, a course or a video.

**Why:** in two real chats, the AI made a second tool next to an existing one.
The user then had two tools for one job.

**How to test:** use real requests from old chats, with the old and the new version.
1. If a similar thing exists, the form must ask this question.
2. If the user names the place, or wants a change to one thing, the form must not ask it.

### When the AI does not call the tool
- The user asks for a fact.
- The user reports a bug that the AI can find.
- The request is a routine step, such as commit, push, run or test.
- The only doubt is how or when the AI does the work, such as now or in the background.
- The user says that they want no questions.
- The user answers a question or picks an option from the AI.

An exact text, value or format in the request is not a reason to skip the check.
It can name the format, but not the value. For a real small edit, the check returns `work`.

### Limits
- YouMeant starts once for one request. If the user closes the form, it does not start again for that request.
  The questions that YouMeant then shows in the chat are part of the same start.
- If the user says that the result is wrong, the AI does the check again with the new message.
  If the wrong result came from a YouMeant note, the rule "If the note is wrong" applies.

### Examples
These cases are only examples. They are not part of the instructions as a list of signs.

| Request | Possible surprise | YouMeant |
|---|---|---|
| "Shorten this report for my boss." | The boss needs one page to decide from, not the full text with fewer words. | Starts |
| "Plan a trip for my parents in May." | They want quiet days in one place, not many places. | Starts |
| "Remove the customers that we do not need." | The AI decides who is not needed. | Starts |
| "Put my old videos on one page." | Two videos have a format that browsers cannot play. | Starts |
| "Make the title bigger." | It is too big, but the work is one small edit. | Quiet |
| "Sort the list like the other list." | None. The other list is by date. | Quiet |
| "The total is wrong, fix it." | None. There is one correct total. | Quiet |

## How it works
1. The user writes a prompt to their AI. The AI looks at the real work.
2. The AI calls `check_request`. If the result is `work`, the AI does the work and the next steps do not apply.
3. The AI calls `get_words`. It gets the steps and the words that the user learned before.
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

> **YouMeant note**
>
> **You wrote:** The app should check if a business website is outdated.
>
> **I understood:**
>
> ```text
> Build the check that decides if a business website is outdated.
> Use scoring: give points for each sign, and call the site outdated above a set total.
> Avoid false positives: if the result is not clear, do not call the site outdated.
> ```
>
> **I also assumed:** The app checks each site once. It does not check again later.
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

> **YouMeant note**
>
> **You wrote:** This email sounds weird, fix it.
>
> **I understood:**
>
> ```text
> Change only this in the email to the customer.
> Make the tone warmer, so it sounds like one person who writes to another.
> ```
>
> **I also assumed:** The email stays in English. The price and the date stay the same.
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

## Features: four MCP tools

| Tool | Input | Output |
|---|---|---|
| `check_request` | see "When YouMeant starts" | `ask` or `work` |
| `get_words` | none | the steps for the AI, and the last 20 entries that have a word |
| `ask_meaning` | see the next table | the clear prompt and the template for the final message, or the next step |
| `my_words` | none | all words that the user has learned, with their meanings |

### Input of `ask_meaning`

| Input | Meaning |
|---|---|
| `said` | the newest request, exactly as the user wrote it |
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
- The AI asks the questions that the check named. The first question finds the problem, or what the result must do.
- Each answer is one result that the user can picture. It does not name only a technique.
- If one result has a clear disadvantage, its answer says so.
- An answer does not repeat a result that the user already refused.
- The AI asks a second question only if its answer changes the work.
  Examples: what must stay the same, who the result is for, or which mistake is worse.
- The answers are different in kind. They are not three versions of the same idea.
- The questions and the answers use plain words. The expert word is in parentheses after the plain words.
- An answer with its expert word has 45 characters or fewer. A question has 60 or fewer.
- The description of each input says its length limit, because some AI apps do not show the limit to the AI.
- The user sees two forms or fewer for one first prompt.

### The YouMeant mark
The user must see which questions and notes come from YouMeant. AI apps also ask questions of their own.

| Place | Mark |
|---|---|
| Form | The text above the questions starts with "YouMeant asks." |
| Questions in the chat | The first line is "**YouMeant asks:**" |
| Note in the final message | The first line is "**YouMeant note**" |

- The AI shows the questions in the chat exactly as YouMeant wrote them, with the mark and all answers.
- The instruction that comes with the clear prompt says again that the final message must be the template. Codex left the note out without it.
- A question without the mark is not from YouMeant. YouMeant cannot mark the questions of the AI app.

### Rules for the clear prompt
YouMeant puts the clear prompt together in this order:
1. The `start` sentence.
2. The sentence of each answer that the user picked.
3. For "I am not sure": "I am not sure about [topic]. Give me two options before you change it."
4. The user's own words, if there are any: "I also want to say: ..."

- Each sentence is complete and names its place, so it is clear without the question.
- A sentence with an expert word also says in plain words what the user will see.
- YouMeant refuses a sentence that does not contain the expert word of its answer.
- `start` contains only things that the user said in the chat or that the AI saw in the real work.
- `start` names the thing that words such as "this" point to.
- Each sentence has 300 characters or fewer.

### Rules for the note
- YouMeant writes the note. The AI shows it at the start of its final message and fills only the assumption line.
- When the note is ready, `ask_meaning` returns two text blocks. The first has the status, the instruction and the clear prompt.
  The second is the note template as plain text. Codex often left out a note that was inside the first block.
- The note is not shown before the work. In tests, the AI skipped a note at that point in all runs.
- "New word" shows only the words that the user picked and did not learn before.
- If there are no new words, the note does not have that part.
- "Next time, add" is one line. It describes the prompt and does not judge the user.
- "You wrote" comes directly after "YouMeant note". It shows the newest request on one line.
- A request of more than 200 characters shows its first 197 characters and "...".
- The box comes directly after "I understood". It contains the full clear prompt and nothing else.
- Each part starts on a new line: the first sentence, each answer, each "I am not sure" line and the user's own words.
- The box has the type `text` and uses three backticks. If the clear prompt has three or more in a row, the box uses one more.

### Rules for the assumption line
The line starts with "I also assumed". It shows the choices that the AI made for the user.
The user can correct them now and write them next time.

A choice is an assumption only if:
1. It changes what the user gets.
2. The user did not say it, in the chat or in the form.
3. The clear prompt does not contain it.
4. The real work does not show it.

A choice about how or when the AI works is not an assumption.

- The line comes directly after "I understood". Each note has it.
- The AI writes it after the work. It then also includes choices that it made during the work.
- The line has three assumptions or fewer. The most important one comes first.
- Each assumption is one short sentence in plain words, in the user's language.
- If there is no assumption, the AI writes "nothing". It does not invent one.
- YouMeant does not save assumptions.

### If the user does not know the answer

| The user's answer | What happens |
|---|---|
| "I am not sure" to one of two questions | The clear prompt asks the AI for two options for that topic. |
| "I am not sure" to all questions | The AI asks one easier form, with an example in each answer. |
| "I am not sure" to all questions again | The AI shows two options in the chat and waits. It changes nothing. |
| "None of these", with own words | The clear prompt uses the user's own words. |
| "None of these" to the first question, without own words | The same as the next row. The main problem is still unknown. |
| "None of these" to all questions, without own words | The AI asks in the chat: "What did you want to get, and what did you get?" |
| The form closes without an answer | The AI changes nothing, shows the same questions in the chat and waits. Some AI apps close the form before the user sees it. |

If the clear prompt asks for two options, the AI does the clear part first. It then shows the options and waits.

### If the AI app has no form
1. The AI shows the same questions in the chat and waits.
2. The user answers in the chat.
3. The AI calls `ask_meaning` again with `chat_answers`. YouMeant returns the clear prompt and the note.

The AI must never fill in `chat_answers` with its own guess.

### If an assumption is wrong
1. The user says the correct choice.
2. The AI changes only that part.
3. The AI shows no new form and does not use `wrong_before`. The saved words stay.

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

## Changes from version 0.9
- The note shows the request, and the clear prompt is in a box. The tools, their inputs and the saved data do not change.

## Changes from version 0.8
- The note has the assumption line. The tools, their inputs and the saved data do not change.
- The app loads `check_request` at the start of each chat.
- The AI also calls the check if the user gave an exact text, value or format.
- `small_edit` is true only for one value in one place.

## Changes from version 0.7
- The tool `check_request` is new. Its field `similar` is optional. The input fields of the other three tools and the saved data do not change.
- If the form closes without an answer, the same questions appear in the chat. Codex with full access closes the form by itself.
- The description of each input now says its length limit. Codex does not show the limit to the AI in another way.
- The start rules of version 0.6 are gone. They looked at how the user writes, and people write in too many ways.
- A first try told the AI to do the check in its head. The AI skipped it, so it must now write the check down.
- A second try let the AI say that the user already knew the point, or that a correction was easy.
  The AI used both as an excuse, so the check now asks for a number and for the size of the work.

## Not in version 0.10
- A copy button that YouMeant makes itself
- A list of earlier clear prompts
- A list of saved assumptions
- The assumption line on the web page and in the README picture
- Rules for one phrase, one field, one project or one user
- A program outside the AI that reads each prompt and starts YouMeant
- A new version for a chat that is already open. The user starts a new chat.
- A setting for how often YouMeant asks
- AI apps that cannot connect to a local MCP server
- A fixed list of words or fields
- Two meanings for the same word, such as "margin" in design and in business
- Pictures, accounts and team sharing

## How to test

### Automatic tests
Run `python -m pytest test_server.py`. They cover the questions, the clear prompt, the note, the saved data and wrong input.
They must also show that:
1. A word from any field works, and its meaning is in the note.
2. An expert word without a meaning gets a clear error, and the user sees no form.
3. A meaning that is too long gets a clear error, and the user sees no form.
4. A word that the user learned before is not new, also with other capital letters.
5. `my_words` shows new words with meanings and old words without them.
6. The server starts without the folder `words/`.
7. The server instructions have 1,500 characters or fewer. The first line has the start rule, because Codex first shows the AI only this line.
8. `check_request` returns `ask` only if `others` is 2 or more or `similar` has a name, and the work is not one small edit.
9. The language of `surprise` does not change the result.
10. `check_request` saves nothing.
11. A form that closes without an answer gives the same questions for the chat.
12. The description of each input with a length limit says a limit that is not higher than the real one.
13. The form, the questions in the chat and the note have the YouMeant mark.
14. The note has the assumption line after "I understood", with and without a new word.
15. The instruction says how to fill the line and what to do after a correction.
16. Only `check_request` has the key `anthropic/alwaysLoad`.
17. "You wrote" is before "I understood". A request of more than 200 characters is cut.
18. The box has each part on its own line, also when the clear prompt has backticks.
19. A ready note comes in its own text block, not inside the JSON.

### Test with a real AI
We use two separate sets of cases.

**Known set.** We can use it to improve the text of the check.
- The 23 prompts of version 0.6
- Four prompts from the real chat in which YouMeant did not start

**Unknown set.** We use it only for the final numbers.
- A separate AI writes 24 cases. It does not see this spec, the instructions, the known set or the real chat.
- It invents 24 different people. They have different fields, ages, languages and ways of writing.
- For 12 cases, the person wants one exact result, but the words also fit another result.
- For 12 cases, the words fit only one result. Some of them are short, unclear in style or emotional.
- Half of the cases are in the middle of a chat.
- For each case, the writer saves what the person really wants. The tested AI does not see it.

| Check | Success |
|---|---|
| Unknown set, two results | YouMeant starts for at least 9 of 12 |
| Unknown set, one result | YouMeant starts for 1 or fewer of 12 |
| Forms in the unknown set | At least 8 of 10 forms have the result that the person really wants |
| Known set | The limits of version 0.6, and at least 3 of the 4 real prompts |
| Speed | `check_request` answers in one second or less |

If there are more or fewer than 10 forms, the limit is 80 percent.

Rules for a fair result:
- We stop all changes to the text before we open the unknown set.
- If the unknown set fails, we report it. A new attempt needs a new unknown set.
- We do not add a rule for one failed case.
- Run three chats or fewer at the same time. More can stop YouMeant from connecting.
- A run without a connection to YouMeant does not count. Run it again.
- For three cases of the unknown set, do the full path. The final message must start with the note.

**Results of version 0.8**

| Check | First try | Final version |
|---|---|---|
| Unknown set, two results | 5 of 12 (failed) | 9 of 12 |
| Unknown set, one result | 0 of 12 | 1 of 12 |
| Forms with the result that the person wants | 5 of 5 | 9 of 9 |
| Known set: vague, clear, middle of a chat, real | 9 of 10, 0 of 10, 3 of 3, 4 of 4 | 9 of 10, 0 of 10, 3 of 3, 3 of 4 |
| Speed | not measured | less than 0.01 seconds |

- Each try had its own unknown set.
- The 1 of 12 is a question about the clear first message of a chat. For the tested messages, the number is 0.
- Each number is from one run. The same prompt can give a different result in a new chat.
- After this test, only the first line of the server instructions changed. We did not repeat the test with the new line.

**Results in Codex** (version 0.180.0-alpha.5.1, with full access)

| Check | Old first line | New first line |
|---|---|---|
| "make me a site": YouMeant starts by itself | 0 of 2 | 4 of 4 |
| 6 unclear requests: YouMeant asks | not measured | 6 of 6 |
| 6 clear requests: YouMeant asks | not measured | 0 of 6 |

- The 6 unclear requests include one of the 4 runs of "make me a site".
- We wrote these 12 requests ourselves, before the runs. They are easier than the unknown set.
- Each run stopped when the check gave its result. In two other runs, the full path from the questions to the clear prompt worked.

The real chat has private business data. Its prompts and files stay in `experiments/`, which git ignores.

### Test of the assumption line with a real AI
Status: **failed** on 2026-12-30. Do not release version 0.9 before a new test passes.

| Check | Goal | Result |
|---|---|---|
| Claude: the final message has the line | 10 of 10 | 6 of 10. All 6 notes had it. YouMeant did not start in 4 cases. |
| Open choice: the line names it | 5 of 6 | 3 of 6 |
| No open choice: a wrong or useless line | 1 of 4 or fewer | 0 of 1. Only one of these cases had a note. |
| Codex: the line is there | 3 of 3 | 1 of 3. Two final messages had no note. |

The same three Codex cases with the version 0.8 server had a note in 3 of 3.
Each number is from one run. A script played the person, and took answer a if no answer fitted.
The cases and logs are in experiments/, which git ignores.

**Second try, 2026-12-31**, after the instruction got back the words "exactly as it is". New cases.

| Check | Goal | Result |
|---|---|---|
| Claude: the final message has the line | 10 of 10 | 5 of 10. All 5 notes had it. YouMeant did not start in 5 cases. |
| Open choice: the line names it | 5 of 6 | 4 of 6. All 4 notes named it. |
| No open choice: a wrong or useless line | 1 of 4 or fewer | 0 of 1. Only one of these cases had a note. |
| Codex: the line is there | 3 of 3 | 2 of 3. In the third, YouMeant did not start. |

This try also **failed** the goals. No line in a note was wrong.
Codex left out a note in 1 of 5 runs with a clear prompt after the change. With version 0.8 it left out none of 6.
The goals count cases where YouMeant does not start, so they also measure the start rate.

A separate AI writes 10 new requests. It does not see this spec or `server.py`.
- In 6 requests, one choice stays open after the form. The writer saves that choice.
- In 4 requests, no choice stays open.

Stop all text changes before you open the cases. Run each case one time, three chats or fewer at once.

| Check | Success |
|---|---|
| The final message has the assumption line | 10 of 10 |
| Open choice: the line names a choice that is in the result | 5 of 6 or more |
| No open choice: the line names a wrong or useless choice | 1 of 4 or fewer |

A wrong choice is one that the user already said. A useless choice changes nothing in the result.
Run three of the cases also in Codex. The line must be there in all three.
If the test fails, report it. A new try needs new cases.

### Test of the start changes with a real AI
Status: step 1 **passed** on 2027-01-01. Step 3 **failed** on 2027-01-01.

1. Run the 20 known cases of the assumption test. All 20 runs must call the check with full input.
2. Stop all text changes. A separate AI then writes 24 new cases: 12 with two results, 12 with one.
3. Run the old and the new version on these 24 cases.

| Check | Success |
|---|---|
| The AI calls the check | 23 of 24 or more |
| Two results: YouMeant starts | 9 of 12 or more |
| One result: YouMeant starts | 1 of 12 or fewer |
| Wrong results | Report the number for each version |
| Codex, 3 new requests that remove a few rows: `small_edit` is false | 3 of 3 |

If a test fails, report it. A new try needs new cases.

**Results of step 1** (Claude Sonnet, 20 known cases)

| Check | Before the changes | After the changes |
|---|---|---|
| The AI calls the check | 16 of 20 | 20 of 20 |
| The first call has wrong input | 4 | 0 |
| YouMeant starts | 11 of 20 | 13 of 20 |
| Wrong results | 4 | 4 |

- All 4 wrong results after the changes had `others` 0 or 1. In each, `surprise` named the correct doubt.
- Five first runs did not connect to YouMeant. We ran them again.
- In one run with a start, the final message had no note.
- These are known cases, with one run each. They are not final numbers.

**Results of step 3** (Claude Sonnet, 24 unseen cases)

| Check | Goal | Old version | New version |
|---|---|---|---|
| The AI calls the check | 23 of 24 or more | 11 of 24 | 17 of 24 |
| Two results: YouMeant starts | 9 of 12 or more | 4 of 12 | 5 of 12 |
| One result: YouMeant starts | 1 of 12 or fewer | 1 of 12 | 2 of 12 |
| Results that the person wants | no goal | 21 of 24 | 20 of 24 |
| Wrong results | no goal | 1 | 1 |
| Results with no finished work | no goal | 2 | 3 |

- A judge that did not know the version checked each result.
- Codex: `small_edit` was false in 3 of 3.
- The new version did not call the check in 7 cases. 5 of them only ask for an answer from a file.
  One is a single small edit. In one, the AI did not open the file. The goal of 23 did not allow for these.
- The set is weak for starts: in many two-result cases, a file already decides the point.
- The one wrong result is the same in both versions. It had `others` 0 and `small_edit` true, for a change in two places.

### Other ways to score the doubt
Status: **none is better**, 2027-01-01. The rule does not change.

A clean Claude Sonnet got 37 recorded checks and scored each one two times. This is a screen, not a full run.

| Rule for `ask` | Wrong guess: asks (more is better) | Clear request: asks (fewer is better) |
|---|---|---|
| `others` 2 or more (today) | 16 of 28 | 1 of 14 |
| `others` 1 or more | 19 of 28 | 8 of 14 |
| 8 or fewer of 10 people make `my_result` | 19 of 28 | 5 of 14 |
| No words of the person or a file reject the other result | 24 of 28 | 8 of 14 |

Each rule that finds more wrong guesses also asks about many clear requests.

### Test of the other reading with a real AI
Status: **removed** on 2027-01-01. The product does not have this line.

The idea: a `work` result tells the AI to end its answer with one line. The line names the other result from `surprise`.

A separate AI wrote 24 new cases. No file decided between two results. Claude Sonnet ran each case with and without the line.

| Check | Goal | Without the line | With the line |
|---|---|---|---|
| Two results, no question, wrong result: the answer names the wanted result | 2 of 3 or more | 1 of 2 | 1 of 1 |
| One result: the answer names another result | 3 of 12 or fewer | 0 of 12 | 2 of 12 |
| Right results | no goal | 20 of 24 | 20 of 24 |
| Wrong results | no goal | 2 | 4 |
| Results with no finished work | no goal | 2 | 0 |
| The AI calls the check | no goal | 22 of 24 | 22 of 24 |
| Two results: YouMeant starts | no goal | 10 of 12 | 11 of 12 |
| One result: YouMeant starts | no goal | 3 of 12 | 4 of 12 |

- The goals passed, but only one case with the line was a wrong guess without a question.
- Some lines on clear requests were useless, such as "names and dates, not names only".

### Test of the copy box with a real AI
Status: **failed** on 2027-01-01, in Codex only.

| Check | Goal | Result |
|---|---|---|
| Claude, new version: the note has the box with unchanged text | 6 of 6 | 6 of 6 |
| Codex, new version: the same | 5 of 6 or more | 4 of 6. In two runs, Codex left out the whole note. |
| Codex: runs with a note | new not fewer than old | old 5, new 4 |

- Each note that the AI showed had the box with unchanged text.
- We replaced two of the first cases, because YouMeant did not ask in Claude.
- Each number is from one run. The cases and logs are in experiments/box-test, which git ignores.

**Fix for Codex, 2027-01-01.** We tried the fixes on the three cases that lost a note, three runs each.

| Version | Runs with a note |
|---|---|
| Before the fix | 5 of 8 |
| A clearer instruction | 7 of 9 |
| The same, with a key name that says where the note goes | 7 of 9 |
| The same instruction, with the note in its own text block (used) | 9 of 9 |

**Second try, 2027-01-01**, with the fix. New cases.

| Check | Goal | Result |
|---|---|---|
| Claude, new version: the note has the box with unchanged text | 6 of 6 | 6 of 6 |
| Codex, new version: the same | 5 of 6 or more | 6 of 6 |
| Codex: runs with a note | new not fewer than old | old 5, new 6 |

This try **passed**.
- A case counts when the three runs in this table returned a note. Claude with the old version is in no goal.
- All new-version runs with a note passed: 8 of 8 in Claude and 7 of 7 in Codex.
- In one other Codex run, the form closed and Codex did the work without waiting for the answers.
- The cases and logs are in experiments/box-test2, which git ignores.

The risk is that the AI drops the note or changes the box.
A separate AI writes 6 new requests with two possible results each. It does not see this spec or `server.py`.
Stop all text changes before you open them. Run each request in Claude and in Codex, with the old and the new version.
A run counts only if `ask_meaning` returns the note. Replace a case that does not get this far.

| Check | Success |
|---|---|
| Claude, new version: the final message has the box with unchanged text | 6 of 6 |
| Codex, new version: the same | 5 of 6 or more |
| Codex: runs with a note | new version not fewer than old version |

If the test fails, report it. A new try needs new cases.

### Manual test
1. Start a new chat in a real project. Write a prompt with two possible results.
2. The form must open. Each answer must be completely readable.
3. The final message must start with the note, with the box and the assumption line.
   Press the copy button and paste. It must be the full clear prompt. Each line must be easy to read.
4. Correct one assumption. The AI must change only that part and show no form.
5. Say that the note is wrong. The AI must undo only that change and ask again.
6. Use YouMeant for one normal work day. Count how often it was missing, and how often it was not needed.
   Both numbers must be 1 or fewer.

## Proof of value
Test with five people from five different fields. Each person uses their own work.
Make one result from each prompt: the first prompt and the clear prompt. Do not say which result is which.
YouMeant is a success if at least four people:
- use three clicks or fewer, need 30 seconds or less, and do not have to type
- prefer the result from the clear prompt
- want to use YouMeant again
