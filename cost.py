"""What one customer question costs, and what a thousand cost:   python cost.py

Counts the text the assistant sends with each question (an estimate: about 2.5 characters per token, from Anthropic's
docs) and the text of the recorded replies, then multiplies by the published prices in prices.json.
"""
import json
from pathlib import Path

import assistant
import checks

HERE = Path(__file__).parent
PRICES = json.loads((HERE / "prices.json").read_text())
questions = [q["q"] for q in checks.QUESTIONS["questions"]]
tokens_in = sum(checks.prompt_tokens(q) for q in questions) / len(questions)
tokens_out = sum(checks.estimate_tokens(assistant.answer(q)) for q in questions) / len(questions)
print(f"Each question sends about {tokens_in:,.0f} tokens and gets back about {tokens_out:,.0f} tokens.")
print(f"Prices from {PRICES['source']}, read on {PRICES['read_on']}.\n")
print(f"{'MODEL':20} {'PER QUESTION':>14} {'PER 1,000 QUESTIONS':>22}")
for m in PRICES["models"].values():
    one = (tokens_in * m["input"] + tokens_out * m["output"]) / 1_000_000
    print(f"{m['name']:20} {'$' + format(one, '.5f'):>14} {'$' + format(one * 1000, ',.2f'):>22}")
