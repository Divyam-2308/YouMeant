# YouMeant: product spec, version 0.3

## Goal
Many people use AI to make things, but they do not know the expert words.
They see that a result is wrong, and they cannot say why.
YouMeant lets them use plain words, choose by eye, and learn the expert word.

## User
The user makes something with AI and has no training in that field.
The user can work in any field. Version 0.3 supports web pages and videos.

## How it works
1. The user tells their AI, in plain words, what feels wrong.
2. The AI asks YouMeant for the expert words of that field and the user's taste.
3. **Ask**: YouMeant asks "Are you trying to say one of these?" and shows two or three guesses.
4. If the user picks a guess, the AI makes that change. Go to step 10.
5. **Show**: if the user is not sure, the AI makes one to three better versions. YouMeant adds the current version.
6. The AI looks at pictures of all versions first. It drops each version that is not clearly better than the current one.
   If no version is better, the AI shows nothing. It says so, and it asks what the user wanted to do on the page.
7. YouMeant shows the versions in the browser. Each version has one plain sentence that says what gets better for the user.
8. The user picks one choice and can add plain words.
9. The page shows the expert word, its meaning, and a sentence to use next time.
10. The AI gets the exact instruction and makes the change.
11. YouMeant saves the user's words and the pick. The next guesses start closer to what the user means.

The AI changes nothing before the user answers.
If the first request is already clear, the AI does not ask.

The user's own AI does the thinking. YouMeant needs no API key.

## Features: six MCP tools

| Tool | Input | Output |
|---|---|---|
| `get_words` | field | the word pack, the user's taste, and the steps for the AI |
| `ask_meaning` | field, the user's words, two or three guesses | the instruction for the AI, or the next step |
| `make_choices` | field, choices, page address | an id, and one picture of each version for the AI |
| `show_choices` | id, question | a link; the page opens in the browser |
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

- The guesses must include one about the use of the page, such as the order or the missing information.
- Each guess names the page or the tab.

### The choices from `make_choices`
- Each choice has a word from the pack, a benefit in plain words, and an instruction for the AI.
- **Real page**: the AI gives the address of the running page and CSS for each choice.
  YouMeant takes a picture of the real page with that CSS. It adds a picture of the current page itself.
  The AI does not draw the page again, so the icons, the fonts and the data stay the same.
- **No running page** (video, new work, a page behind a sign-in): the AI gives complete HTML for each choice.
  One choice can be the current version. It has no word.
- Each choice is a finished version that the AI would be happy to deliver. It keeps everything that already works.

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
- YouMeant opens the page in a separate, empty browser profile. It does not use the user's sign-ins and does not change the page.
- The taste file stays on the user's computer: `~/.youmeant/taste.json`.

## Not in version 0.3
- Pictures of the part of the page below the first screen, and of charts that use a canvas
- Versions of a real page that need new content. CSS can move, hide and restyle content only.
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
5. The browser must open and show pictures of the real page. Pick one.
6. The page must show the word. The AI must make the change without more questions.
7. Say: "What words did I learn?" The word must be in the answer.

## Proof of value
Test with five people who do not know design words. Version 0.3 is a success if at least four people:
- find their own problem in the first question
- pick a choice in less than one minute
- like the new result more than the old one
- can explain the new word one day later
