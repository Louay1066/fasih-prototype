# Fasih: Arabic literature assistant prototype

A private page where a student talks in Arabic with three assistants (الناقد، المبدع، المواطن الواعي) about one lesson, «الحمامة المطوقة». Keep this folder and any repository made from it private: the book may not be shared outside the university.

## Start it

1. Copy `.env.example` to `.env` and write your API key after the `=`. Never share or commit `.env`.
2. In this folder, run `.venv\Scripts\python -m uvicorn app.main:app --reload`
3. Open http://127.0.0.1:8000

On a new computer, first run `py -3.12 -m venv .venv`, then `.venv\Scripts\python -m pip install -r requirements.txt`.

`config.py` chooses the model (`MODEL = "luna"`) and sets the limits. `luna` and `terra` need the OpenAI key, `haiku` and `sonnet` the Anthropic key. Restart the server after changing `.env`. Changes in `content/` and `prompts/` apply from the next answer.

## Test it

| Command (after `.venv\Scripts\python -m`) | What it does |
| --- | --- |
| `pytest` | Checks the code. Needs no key and costs nothing |
| `tests.run_scenarios luna haiku` | Asks both models all 30 scenarios. Uses paid credit |
| `tests.run_scenarios luna haiku --only 3,8` | Asks again only scenarios 3 and 8 |
| `tests.run_scenarios score` | Shows each model's result after grading |

The professor fills the `mark` column of `results/grading.csv` with good or bad (جيد or سيئ also work). `results/key.csv` says which model wrote what, so only the developers open it. A new run renames the earlier files instead of replacing them.

Chats and ratings are in `chats.db`. The browser also keeps its own copy to show earlier conversations; clearing the site's data removes it.

## For the professor to check

Nothing below has been approved yet.

- [ ] `content/story.md`: typed from the printed p.64–65 and compared with the PDF letter by letter. One word differs on purpose: «وكان فيها وغُراب» became «وكان فيها وَكرُ غُراب» in passage 3.
- [ ] Passage 2 keeps a printed slip: «الُعقَد» has its vowel mark on the wrong letter. It should probably be «العُقَد».
- [ ] `content/glossary.md`: the four explanations from p.66.
- [ ] `content/background.md`: a draft summary of p.58–62, written by AI. The professor should correct or replace it.
- [ ] `prompts/`: the four drafts from the implementation plan, unchanged.
- [ ] `tests/scenarios.csv`: 1–10 are the required cases from the plan. 11–30 are AI-written stand-ins until the 30 pilot scenarios arrive.
- [ ] The four decisions in the plan. The prototype follows the suggested answers.
- [ ] The AUI support contact to name in the last section of `prompts/shared.md`.
- [ ] Which wording of the opening maxim to keep: p.64 or p.77. The prototype uses p.64.
