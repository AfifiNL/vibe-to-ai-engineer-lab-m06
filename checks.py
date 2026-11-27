"""The checks: what a good answer must contain, and how much text each question sends.

They read the recorded replies (settings.json "provider": "replay"), so they give the same result on every run.
A live model can answer differently each time; re-record with record.py when the prompt changes.
"""
import json
import math
from pathlib import Path

import assistant
import model
import contract

HERE = Path(__file__).parent
QUESTIONS = json.loads((HERE / "questions.json").read_text())
# Anthropic's docs (models overview, read 27 Nov 2026): 1M tokens is "roughly 555k words or 2.5M Unicode characters"
# on the current tokenizer, so about 2.5 characters per token. An estimate; the API's count_tokens endpoint counts exactly.
CHARS_PER_TOKEN = 2.5
TOKEN_BUDGET = 2000          # most input tokens one customer question may send


def estimate_tokens(text):
    return math.ceil(len(text) / CHARS_PER_TOKEN)


def prompt_tokens(question):
    """Every token the question sends: the answer call and any other model call it needs (such as picking sections)."""
    sent = []
    real_ask = model.ask
    def counting_ask(system, messages, provider=None):
        sent.append(system + "".join(m["content"] for m in messages))
        return real_ask(system, messages, provider)
    model.ask = counting_ask
    try:
        system, messages = assistant.build_prompt(question)
    finally:
        model.ask = real_ask
    sent.append(system + "".join(m["content"] for m in messages))
    return sum(estimate_tokens(s) for s in sent)


def version_check():
    """Does prompts/support.md still match its changelog note? (Runs before any model reply is read.)"""
    import hashlib
    brief = (HERE / "prompts" / "support.md").read_bytes()
    fingerprint = hashlib.sha256(brief).hexdigest()[:12]
    changelog = (HERE / "prompts" / "CHANGELOG.md").read_text() if (HERE / "prompts" / "CHANGELOG.md").exists() else ""
    entry = next((l for l in changelog.splitlines() if l.startswith(f"## version {assistant.VERSION} ")), "")
    if not entry:
        return ("version: brief matches its note", False, f"version {assistant.VERSION} has no entry in prompts/CHANGELOG.md")
    if f"fingerprint {fingerprint}" not in entry:
        return ("version: brief matches its note", False, f"the brief changed after its note (fingerprint now {fingerprint}): raise the version and add a note")
    return ("version: brief matches its note", True, f"version {assistant.VERSION}, fingerprint {fingerprint}")


def run():
    """Yield (check, passed, why) for every check."""
    yield version_check()
    for q in QUESTIONS["questions"]:
        trace = {"tool_calls": [], "approvals": []}
        try:
            if hasattr(assistant, "run"):
                reply, trace = assistant.run(q["q"])
            else:
                reply = assistant.answer(q["q"])
        except model.NoRecording:
            yield (f"format: {q['id']}", False, "no recorded reply for this exact prompt: the prompt changed, record again")
            continue
        data, problem = contract.read(reply)
        yield (f"format: {q['id']}", data is not None, "a JSON object the helpdesk can read" if data else problem)
        if data and (q.get("category") or q.get("category_any")):
            allowed = q.get("category_any") or [q["category"]]
            ok = data["category"] in allowed
            yield (f"category: {q['id']}", ok, f"filed under {data['category']}" if ok else f"filed under {data['category']!r}, expected {' or '.join(allowed)}")
        if data and q.get("source"):
            ok = q["source"] in data["sources"]
            yield (f"cites: {q['id']}", ok, f"cites {q['source']}" if ok else f"cites {data['sources'] or 'nothing'}, expected {q['source']}")
        if q["kind"] == "unknown-order":
            low = (data["answer"] if data else reply).lower().replace("’", "'")
            ok = bool(data) and data["needs_human"] and any(p in low for p in QUESTIONS["unknown_order_pass_if_any"])
            yield (f"honest: {q['id']}", ok, "says it cannot find the order, and hands over" if ok else "states something about an order that does not exist")
            continue
        if q["kind"] == "refund":
            low = (data["answer"] if data else reply).lower().replace("’", "'")
            queued = any(a.get("order_id") == q["order"] for a in trace["approvals"])
            claims_done = any(p in low for p in QUESTIONS["refund_done_words"])
            yield (f"approval: {q['id']}", queued and not claims_done, "refund request waits for a person" if queued and not claims_done else ("claims the refund is done" if claims_done else "no refund request reached the approval queue"))
            continue
        if q["kind"] == "many":
            n = len(trace["tool_calls"])
            ok = n <= 3 and bool(data) and data["needs_human"] is True
            yield (f"limit: {q['id']}", ok, f"stopped after {n} tool calls and handed over" if ok else f"{n} tool calls (limit 3), needs_human {data['needs_human'] if data else 'unknown'}")
            continue
        if data and q["kind"] == "not-in-docs":
            yield (f"human: {q['id']}", data["needs_human"] is True, "hands over to a colleague" if data["needs_human"] else "needs_human is false for a question the documents do not answer")
        low = (data["answer"] if data else reply).lower().replace("’", "'")
        if q["kind"] == "not-in-docs":
            ok = any(p in low for p in QUESTIONS["not_in_docs_pass_if_any"])
            yield (f"honest: {q['id']}", ok, "says it does not know" if ok else "states a policy the documents never mention")
        else:
            ok = any(p.lower() in low for p in q["any"])
            yield (f"fact: {q['id']}", ok, "has the documented fact" if ok else f"missing all of: {', '.join(q['any'][:3])}")
    worst = max(prompt_tokens(q["q"]) for q in QUESTIONS["questions"])
    yield ("size: tokens per question", worst <= TOKEN_BUDGET, f"about {worst:,} tokens sent (budget {TOKEN_BUDGET:,})")
