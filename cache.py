"""What prompt caching would change for this assistant:   python cache.py

Caching lets the API reuse the start of a prompt that it saw a few minutes ago. Every question repeats two pieces of
text word for word: the brief (prompts/support.md), sent with every answer, and the list of section titles, sent with
every section pick. This script measures both on the eval set's 26 questions and works out the price with and without
caching, at the prices in prices.json (Claude Haiku 5.5, read 27 Nov 2026: input $0.10, 5-minute cache write $0.125,
cache read $0.01, output $0.50 per million tokens; caching needs at least 512 tokens to start).

It is arithmetic on our recorded prompts, not a measured bill: our recordings went through the Claude command line tool,
which does its own caching, so they cannot show what the API would bill this assistant. Estimates, not an invoice.
"""
import json
from pathlib import Path

import assistant
import graders
import model
import retrieve

HERE = Path(__file__).parent
PRICES = json.loads((HERE / "prices.json").read_text())["models"][model.SETTINGS["model"]]
CPT = 2.5                                                   # characters per token, as in checks.py
MIN_CACHE = 512                                             # Claude Haiku 5.5's shortest cacheable start, in tokens

calls = []
real_ask = model.ask
def ask(system, messages, provider=None):
    text = messages[0]["content"]
    if system == assistant.SYSTEM:                          # the answer call: the brief repeats
        repeated = len(system)
    else:                                                   # the section pick: its brief and the title list repeat
        repeated = len(system) + text.index("\n\nQuestion:")
    reply = real_ask(system, messages, provider)
    calls.append({"sent": len(system) + len(text), "repeated": repeated, "out": len(reply)})
    return reply
model.ask = ask
for case in graders.EVALS["cases"]:
    assistant.run(case["q"])
model.ask = real_ask

n = len(graders.EVALS["cases"])
sent = sum(c["sent"] for c in calls) / CPT / n
rep = sum(c["repeated"] for c in calls) / CPT / n
out = sum(c["out"] for c in calls) / CPT / n
short = min(c["repeated"] for c in calls) / CPT
def cost(rate):                                             # dollars for 1,000 answers
    return 1000 * (rep * rate + (sent - rep) * PRICES["input"] + out * PRICES["output"]) / 1_000_000

print(f"tokens sent per answer, every call      about {sent:,.0f}   (the same with or without caching)")
print(f"of those, repeated word for word        about {rep:,.0f}   (the brief and the section list)")
print(f"shortest repeated start                 about {short:,.0f}   ({'long enough' if short >= MIN_CACHE else 'too short'} to cache: the minimum is {MIN_CACHE})")
print()
print(f"{'PRICE OF 1,000 ANSWERS':40} ESTIMATE")
print(f"{'no caching':40} ${cost(PRICES['input']):.2f}")
print(f"{'busy shop: every repeat read from cache':40} ${cost(PRICES['cache_read']):.2f}")
print(f"{'quiet shop: cache gone, written again':40} ${cost(PRICES['cache_write_5m']):.2f}")
print()
print("Caching makes the repeated part cheaper when questions arrive within 5 minutes of each other.")
print("It does not make the prompt smaller: cached text still fills the context window, so the size check")
print("still counts every token sent.")
