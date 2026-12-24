# YouMeant: product spec, version 0.2

## Goal
Many people use AI to make things, but they do not know the expert words.
They see that a result is wrong, and they cannot say why.
YouMeant lets them use plain words, choose by eye, and learn the expert word.

## User
The user makes something with AI and has no training in that field.
The user can work in any field. Version 0.2 supports web pages and videos.

## How it works
1. The user tells their AI, in plain words, what feels wrong.
2. The AI asks YouMeant for the expert words of that field and the user's taste.
3. **Ask**: YouMeant asks "Are you trying to say one of these?" and shows two or three guesses.
4. If the user picks a guess, the AI makes that change. Go to step 9.
5. **Show**: if the user is not sure, the AI makes two to four choices. Each choice changes one idea.
6. YouMeant shows the choices in the browser. The page does not name the ideas.
7. The user picks one choice and can add plain words.
8. The page shows the expert word, its meaning, and a sentence to use next time.
9. The AI gets the exact instruction and makes the change.
10. YouMeant saves the user's words and the pick. The next guesses start closer to what the user means.

The AI changes nothing before the user answers.
If the first request is already clear, the AI does not ask.

The user's own AI does the thinking. YouMeant needs no API key.

## Features: five MCP tools

| Tool | Input | Output |
|---|---|---|
| `get_words` | field | the word pack, the user's taste, and the steps for the AI |
| `ask_meaning` | field, the user's words, two or three guesses | the instruction for the AI, or the next step |
| `show_choices` | field, question, choices | a link; the page opens in the browser |
| `get_choice` | link id | the pick, the user's words and the instruction, or "waiting" |
| `my_words` | none | all words that the user has learned |

### The question from `ask_meaning`
- Each guess has a word from the pack, a short plain question, and an instruction for the AI.
- The plain question names the place on the page. Example: "Is the space inside the lead cards too small?"
- The user sees the plain question and the expert word: "Is the space inside the lead cards too small? (padding)"
- Two more answers are always there: "I am not sure. Show me pictures." and "Something else".
- The user can add their own words.
- The AI app shows the question as a form. If the app has no forms, the AI asks the same question in the chat.
- YouMeant cannot save an answer from the chat.

### The choices from `show_choices`
Each choice has a preview (HTML), a word from the pack, and an instruction for the AI.
One choice can be the current version. It has no word.

## Word packs
- A word pack is one JSON file for one field.
- Each word has four parts: the word, its meaning, what people say, and what to tell the AI.
- To add a field, add one file. The code does not change.

## Screens
1. **Choose**: the question, the numbered choices, a text field, a "Pick" button for each choice, and a "None of these" button. A choice can open at full size.
2. **Learn**: the expert word, its meaning, and the sentence to use next time with a "Copy" button.
3. **Closed link**: a sentence that tells the user to go back to their AI.

## Safety
- The page is available only on the user's computer. The link contains a random key.
- Previews cannot run scripts.
- The taste file stays on the user's computer: `~/.youmeant/taste.json`.

## Not in version 0.2
- A question before the prompt goes to the AI. The AI reads the prompt first, and then it asks.
- More than one guess in one answer. The user can add the second problem in their own words.
- Other fields, such as writing, images and app logic
- Picks of parts from different choices ("the top of 3, the color of 1")
- User tasks, such as "Where would you click to see all leads?"
- Accounts, a website and team sharing

## How to test
1. Run `python -m pytest test_server.py`. All tests must pass.
2. Connect the tool to an AI. Say: "My page feels messy. Use youmeant."
3. The question must show two or three guesses. Pick a guess. The AI must make that change only.
4. Say it again, and answer "I am not sure. Show me pictures."
5. The browser must open and show the choices. Pick one.
6. The page must show the word. The AI must make the change without more questions.
7. Say: "What words did I learn?" The word must be in the answer.

## Proof of value
Test with five people who do not know design words. Version 0.2 is a success if at least four people:
- find their own problem in the first question
- pick a choice in less than one minute
- like the new result more than the old one
- can explain the new word one day later
