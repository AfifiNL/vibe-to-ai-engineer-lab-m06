"""The till roll: one line per answer in logs/answers.jsonl, written by assistant.reply().

Each line says when, which version of the brief answered, what happened (answered, handed over, guard, fallback), how many
model calls it took, the estimated tokens and cost, and the seconds the calls took. It never stores the customer's words
or name: a short fingerprint of the message is enough to find it again in the helpdesk.
Cost is an estimate (about 2.5 characters per token, the prices in prices.json), not an invoice. In replay the seconds
are the ones measured when the reply was recorded.
"""
import datetime as dt
import hashlib
import json
import os
from pathlib import Path

HERE = Path(__file__).parent
CHARS_PER_TOKEN = 2.5


def log_path():
    return Path(os.environ.get("LARKFIELD_LOG", HERE / "logs" / "answers.jsonl"))


def price(calls):
    p = json.loads((HERE / "prices.json").read_text())["models"][json.loads((HERE / "settings.json").read_text())["model"]]
    return sum(c["chars_in"] / CHARS_PER_TOKEN * p["input"] + c["chars_out"] / CHARS_PER_TOKEN * p["output"] for c in calls) / 1_000_000


def write(question, version, data, outcome, calls, when=None):
    secs = [c["seconds"] for c in calls if c.get("seconds") is not None]
    line = {"time": (when or dt.datetime.now()).isoformat(timespec="seconds"), "version": version,
            "message": hashlib.sha256(question.encode()).hexdigest()[:10], "category": data.get("category"),
            "outcome": outcome, "calls": len(calls),
            "tokens_in": round(sum(c["chars_in"] for c in calls) / CHARS_PER_TOKEN),
            "tokens_out": round(sum(c["chars_out"] for c in calls) / CHARS_PER_TOKEN),
            "cost_usd": round(price(calls), 6), "seconds": round(sum(secs), 1)}
    p = log_path()
    p.parent.mkdir(exist_ok=True)
    with p.open("a") as f:
        f.write(json.dumps(line) + "\n")
    return line


def read(day=None):
    p = log_path()
    if not p.exists():
        return []
    lines = [json.loads(l) for l in p.read_text().splitlines() if l.strip()]
    return [l for l in lines if day is None or l["time"].startswith(day)]
