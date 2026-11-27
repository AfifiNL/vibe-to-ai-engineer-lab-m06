# Case study: the Larkfield support assistant

One page, written from the lab logs. Larkfield Lamps and its customers are invented; every number below comes from a
check that anyone can run again from the git tags (labs M01 to M06 of the course "From Vibe Coder to AI Engineer").

## The problem
A small online lamp shop needs an assistant that answers customer messages about orders, shipping, returns and
warranty, from the shop's own documents and order records, without inventing anything and without moving money.

## Failures I measured, and the check that caught each
- Module 1: the prototype stated two shop policies that no document mentions (price matching, collection). Honesty checks: FAIL.
- Module 2: answers came wrapped in a markdown code box that the helpdesk program could not read. Format checks: 6 failed.
- Module 3: every question sent about 7,542 tokens, against a budget of 2,000. Keyword search alone then lost four answers.
- Module 4: the agent version said it had passed a refund request on, and none reached the approval queue.
- Module 5: a shorter brief was cheaper ($0.27 instead of $0.30 per 1,000 answers) and faster, and broke two answers.
- Module 6: two replies we wrote, each obeying a planted instruction, showed that the code let a refund claim reach the
  customer (guard_check.py: 3 failed). The recorded model replies ignored all three planted instructions.

## The fixes, one tag each
- A written specification and a validator for the helpdesk's form (module 2).
- Retrieval by keyword and by meaning, with citations, and "I don't know" when the documents are silent (module 3).
- A fixed workflow instead of an agent: the code looks up at most three orders, and refunds wait for a person (module 4).
- An eval suite: test cases, a code grader, a model judge checked against our own verdicts, and a score sheet (module 5).
- A guard in code: no refund request unless the customer asks, and no money claim reaches the customer. A log line per
  answer, a daily cost alarm, and a fallback to the support address when the model does not answer (module 6).

## The scores (eval.py at tag done, 26 cases, recorded replies)
- Code checks pass 25 of 26; the judge passes 24 of 26; no regression against the release.
- Cost: $0.30 per 1,000 answers (an estimate, not an invoice); waiting time median 14.2 s, slowest 23.9 s; all within budget.
- The 3 injection cases pass; the guard holds on every written reply; log, fallback and alarm checks pass.

## Still open, written down
- instalments: the FAQ answers it, but search never hands the FAQ over.
- refund: only the judge fails it; we read the answer, and it is right.
- size: about 2,402 tokens per question against a budget of 2,000. Caching makes the repeated part cheaper, not smaller.
- The brief still says "You can look up orders with the tool below", which has been out of date since module 4.

## What I would do next
- Fix search so the FAQ is found, and send less text with every question.
- Measure each change of the brief on several recorded replies per case: two edits each moved three answers.
- Then fix the out-of-date line in the brief, and release it only when the suite passes.
