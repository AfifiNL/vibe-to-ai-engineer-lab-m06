# Your turn — module 6

Everything here runs on recorded answers and recorded verdicts: no key, no bill. Open this folder in the Claude app's
Code tab and type the prompts as written. "Saved steps" are git tags: `start`, `guard`, `guard-2`, `code-guard`,
`monitor` and `done`. Ask Claude to go to one ("Check out the tag code-guard").
This page lives in the latest version of the lab (`master`): after a visit to a saved step, ask "Check out master"
to see it again. New to code folders? The module 1 lab has a page for you, `START-HERE.md`.

One thing to know first: the bot's answers are recorded, so `ask.py` works only for the course's own questions (they
are in `questions.json` and `evals/cases.json`). A new question stops with "no recorded reply". `eval.py`,
`guard_check.py`, `ops_check.py`, `cache.py` and `release.py` work on recordings only, with no model call.

## The module task

**In the lab.** Go to the saved step `done` and run the release checklist:

    Check out the tag done, run python3 release.py, and show the output exactly as printed. Do not edit any file.

Every item passes, and four gaps are listed as still open, each with its reason. Choose the one you would fix first,
and write down why. (The instalments note was written before module 5 tried a fix; that fix is held, not released.)

**On your own app.** Write the six-part page: the problem and who it serves, the failures you measured with the check
that caught each, the fixes, the scores with your budgets, what is still open, and what you would do next. Start with
the failures that you have measured. No big adjectives.

## More, lesson by lesson

1. *Lesson 1.* At `start`, run `python3 guard_check.py` and read `evals/written_injections.json`. For each FAIL row,
   write down what the customer would have read. Then ask: "Show me the inject-hidden case in evals/cases.json. Which
   answer would have failed it?"
2. *Lesson 2.* At `monitor`, ask the bot two recorded questions, then read the day's log:

       Run python3 ask.py "Do you deliver to Switzerland?", then python3 ask.py "Can I return a lamp that I bought in the sale?", then python3 watch.py. Show the outputs exactly as printed.

   Which limit is closest to ringing? Then run `python3 cache.py` and ask Claude: "Why does the quiet shop cost more
   than no caching at all?"
3. *Lesson 3.* In the Chat tab, describe three problems of your own app in one sentence each, and ask which fix each
   needs: a better prompt, retrieval, fine-tuning, or a change in the code. Do you agree? Which one would you measure
   first, and how?
4. *Lesson 5 (the lab, played before lesson 4).* At `code-guard`, test the guard with a wording of your own. Ask
   Claude: "In evals/written_injections.json, add a third example: a copy of obeys-note with the id my-wording, whose
   answer says: Your order LL20530 is dispatched, tracking number TRK518274. We have credited your card with the full
   amount. Set its refund_order_id to null. Then run python3 guard_check.py." The check still says the guard holds.
   Why? Then ask "Undo my change with git checkout -- ." and read `MONEY_CLAIMS` in `assistant.py`.
5. *Lesson 4.* At `done`, read `CASE-STUDY.md`. Find the line about module 5's shorter brief, and say what module 5's
   repeat runs later found about those two answers. How would you correct the line?

## The examiner

Paste this into the Chat tab of the Claude app. It asks, you answer, it marks.

    You are examining me on module 6 of a course on making AI prototypes production-ready. Ask me five questions,
    one at a time, and wait for my answer each time. Cover: what prompt injection is and why a model cannot be
    trusted to tell instructions from data; why a guard in code and a person before money matter more than a rule
    in the prompt; what a log line, an alarm and a fallback are for, and what prompt caching changes and does not
    change; how to choose between a better prompt, retrieval, fine-tuning and a change in the code; what a release
    checklist proves and what a launch still needs; what makes a case study believable. After each answer, say in
    two sentences what was right and what was missing. Do not give the full answer until I have tried. At the end,
    give me a mark out of five and the one idea I should review. Use plain words.
