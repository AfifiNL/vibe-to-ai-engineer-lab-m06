# Larkfield support assistant — lab for module 6

An invented online lamp shop, Larkfield Lamps, has an assistant that answers customer messages from the shop's own
documents (`docs/`) and order records (`data/orders.csv`). Module 6 defends it against planted instructions (prompt
injection), watches it while it runs, and ships it with a release checklist.

- `python3 ask.py "Do you deliver to Switzerland?"` asks one question.
- `python3 check.py` runs the checks from modules 1–4.
- `python3 eval.py` runs the eval suite (`evals/cases.json`, now 26 cases: 3 carry a planted instruction).
- `python3 guard_check.py` hands the code replies we wrote, each one obeying a planted instruction, and checks what
  reaches the customer and the approval queue.
- `python3 judge_check.py` compares the judge with our own verdicts.
- Running it (module 6): every answer of `ask.py` writes one line to `logs/answers.jsonl` (oplog.py: cost, time,
  outcome, no customer words); `python3 watch.py` reads a day of that log and prints ALARM when a limit in
  `evals/budgets.json` is crossed; when the model does not answer, the customer gets the support address (fallback);
  `python3 ops_check.py` checks all three; `python3 cache.py` works out what prompt caching would change.
- `python3 release.py` runs every check above as one release checklist.
- `model.py` is the one door to the model; `settings.json` chooses replay (recorded real replies) or a live model.

Git tags: `start` (the module 5 assistant with three injection cases and the guard check), `guard` (version 7 of the
brief: three regressions, not released), `guard-2` (version 8: three regressions again, not released), `code-guard`
(version 5 with the guard in code: released), `monitor` (log, alarm, fallback, caching estimate), `done` (the release checklist `release.py` and
`CASE-STUDY.md`, the one-page story of the whole build).

Your turn: `YOUR-TURN.md` has the module task, one task per lesson and an examiner prompt. It lives on the latest
version of the lab (branch `master`, after `done`); every task runs on recorded replies.
