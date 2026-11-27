# Lab instructions for Claude (Larkfield support assistant)

This folder is a training lab for the course "From Vibe Coder to AI Engineer". Larkfield Lamps, its staff, customers
and orders are invented.

- If `check.py` exists, run `python3 check.py` after every change and report the result line by line. If it does not
  exist yet, say so; do not create one unless asked.
- Before any change to `prompts/support.md` is called done, run `python3 eval.py` and show the score sheet. A change
  with a REGRESSION or OVER BUDGET line is not released.
- Before a release, run `python3 release.py` and show the checklist. A release needs every item to pass; known gaps stay
  listed with their reasons.
- Never copy customer messages into logs: `logs/answers.jsonl` keeps a fingerprint of each message, not its words.
- Do not edit anything in `docs/` (the shop's documents) or `recordings/` (recorded model replies) unless asked.
- Never open, print or show the `.env` file or any API key.
- Keep `model.py` as the only place that talks to a model.
- Explain each change in plain words for someone who does not write code.
