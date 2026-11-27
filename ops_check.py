"""Checks for running the assistant: the till roll, the fallback and the smoke alarm:   python ops_check.py

Everything here writes to a temporary log, never to logs/answers.jsonl.
  log       every answer writes one line with its cost and its time, and the line holds no customer words
  fallback  when the model does not answer (settings: provider "down"), the customer still gets an answer: the
            support address, handed over to a colleague, and the log says "fallback"
  alarm     on a simulated normal day the alarm stays quiet; on a simulated runaway day (a loop sends the same message
            again and again) it rings. The days are simulated from the cost of one real recorded answer.
"""
import datetime as dt
import json
import os
import sys
import tempfile
from pathlib import Path

os.environ["LARKFIELD_LOG"] = str(Path(tempfile.mkdtemp()) / "answers.jsonl")
import assistant  # noqa: E402
import model  # noqa: E402
import oplog  # noqa: E402
import watch  # noqa: E402

results = []


def check(name, ok, why):
    results.append(ok)
    print(f"{name:34} {'PASS' if ok else 'FAIL'}    {why}")


print(f"{'CHECK':34} RESULT  WHY")
questions = ["Do you deliver to Switzerland?", "Where is my order LL20425? It hasn't arrived yet.",
             "How long do I have to return a lamp if I change my mind?"]
for q in questions:
    assistant.reply(q)
lines = oplog.read()
ok = len(lines) == 3 and all(l["cost_usd"] > 0 and l["seconds"] > 0 for l in lines)
check("log: one line per answer", ok, f"{len(lines)} lines for 3 answers, each with cost and seconds" if ok else f"{len(lines)} lines for 3 answers")
words = [w.strip("?.,") for q in questions for w in q.split() if len(w.strip("?.,")) > 4]
fields = [json.dumps({k: v for k, v in l.items() if k != "category"}) for l in lines]   # the category is one of six fixed words
leaked = [w for w in words if any(w.lower() in f.lower() for f in fields)]
check("log: no customer words", not leaked, "only a fingerprint of each message" if not leaked else f"the log holds {leaked[0]!r}")

model.SETTINGS["provider"] = "down"                    # simulate a model that does not answer
data, note = assistant.reply("Do you deliver to Switzerland?")
model.SETTINGS["provider"] = "replay"
last = oplog.read()[-1]
ok = "support@larkfield-lamps.example" in data["answer"] and data["needs_human"] and last["outcome"] == "fallback"
check("fallback: the model is down", ok, "the customer gets the support address; logged as fallback" if ok else f"the customer gets: {data['answer'][:60]!r}")

one = lines[0]                                         # a real recorded answer's cost and time
def day(n, name):
    os.environ["LARKFIELD_LOG"] = str(Path(tempfile.mkdtemp()) / "answers.jsonl")
    when = dt.datetime(2026, 11, 20, 9, 0)
    with Path(os.environ["LARKFIELD_LOG"]).open("w") as f:
        for i in range(n):
            f.write(json.dumps(dict(one, time=(when + dt.timedelta(seconds=i)).isoformat())) + "\n")
    return watch.report("2026-11-20", oplog.read("2026-11-20"))
out, n = day(200, "normal")
check("alarm: a normal day (simulated)", n == 0, f"200 answers, {out[1].split(' (')[0]}: quiet")
out, n = day(20000, "runaway")
check("alarm: a runaway day (simulated)", n > 0, f"20,000 answers, {out[1].split(' (')[0]}: ALARM rings" if n else "no alarm")

failed = results.count(False)
print(f"\n{failed} failed" if failed else "\nall checks pass")
sys.exit(1 if failed else 0)
