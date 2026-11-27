# Larkfield support assistant — lab for module 5

An invented online lamp shop, Larkfield Lamps, has an assistant that answers customer messages from the shop's own
documents (`docs/`) and order records (`data/orders.csv`). Module 5 adds an evaluation suite: a set of customer
messages with what a good answer must contain, graders that score every answer, and a score sheet that compares each
change with the last release.

- `python3 ask.py "Do you deliver to Switzerland?"` asks one question.
- `python3 check.py` runs the checks from modules 1–4.
- `python3 eval.py` runs the eval suite (`evals/cases.json`): code checks, a model judge (`prompts/judge.md`), and the
  score sheet against `scores/release.json` with the budgets in `evals/budgets.json`.
- `python3 judge_check.py` compares the judge with our own verdicts (`evals/judge_examples.json`).
- `model.py` is the one door to the model; `settings.json` chooses replay (recorded real replies) or a live model;
  provider `record-missing` replays what exists and records only prompts that have no recording yet.

The git tags mark the states shown in the course: `start`, `eval-set`, `judge` (first judge, too little to read),
`judge-2` (second judge, grades form it was not asked to), `judge-fixed`, `scores`, `shorter` (the tempting change, two
regressions), `done` (back to version 5, the suite as the release rule).
