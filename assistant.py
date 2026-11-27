"""Larkfield support assistant: a fixed workflow. The code looks up the orders a question names (at most three) and
files a refund request from the answer's refund field; refunds wait for a person. The model only writes the answer.

It sends only the document sections a question needs (picked by meaning and by keyword, module 3), and it may say that
it does not know. Its brief is prompts/support.md; the brief's "version:" line says which version is answering.
"""
from pathlib import Path

import json
import re

import contract
import model
import retrieve
import tools

DOCS = Path(__file__).parent / "docs"

PROMPT_FILE = Path(__file__).parent / "prompts" / "support.md"
VERSION, SYSTEM = PROMPT_FILE.read_text().split("---\n", 1)          # the header line says which version this is
VERSION = VERSION.split(":", 1)[1].strip()


def build_prompt(question):
    found = retrieve.search_both(question)
    pages = "\n\n".join(f"<document name=\"{s['doc']}\" section=\"{s['title']}\">\n{s['text']}\n</document>" for s in found)
    messages = [{"role": "user", "content": f"Here are the parts of our shop documents that match the question:\n\n{pages or '(no matching documents)'}\n\nCustomer question: {question}"}]
    return SYSTEM, messages


MAX_LOOKUPS = 3         # a question may look up at most three orders; the rest goes to a person
ORDER_RE = re.compile(r"\bLL\d{5}\b")


def run(question):
    """A fixed workflow: the code looks up the orders the question names (at most three), the model writes the answer
    from the documents and the records, and the code files a refund request when the model fills the refund field.
    The model never calls anything itself. Returns (final reply, trace)."""
    system, messages = build_prompt(question)
    tools.APPROVALS.clear()
    trace = {"tool_calls": [], "approvals": tools.APPROVALS}
    ids = list(dict.fromkeys(ORDER_RE.findall(question.upper())))
    records = []
    for order_id in ids[:MAX_LOOKUPS]:
        result = tools.lookup_order(order_id)
        trace["tool_calls"].append({"name": "lookup_order", "args": {"order_id": order_id}, "result": result})
        records.append(result)
    if ids:
        note = "Order records for this question:\n" + json.dumps(records)
        if ids[MAX_LOOKUPS:]:
            note += f"\nNot looked up (limit of {MAX_LOOKUPS} per question): {', '.join(ids[MAX_LOOKUPS:])}. A colleague will check those."
        messages = [{"role": "user", "content": messages[0]["content"] + "\n\n" + note}]
    trace["given"] = messages[0]["content"]           # what the model was given (the judge reads the same)
    raw = model.ask(system, messages)
    data, problem = contract.read(raw)
    if data is None:
        return raw, trace
    if data.get("refund_order_id"):
        tools.request_refund(data["refund_order_id"], reason=question[:120])
    if ids[MAX_LOOKUPS:] or any(not r["found"] for r in records):
        data["needs_human"] = True              # the code decides this, not the model
    return json.dumps(data), trace


def answer(question):
    system, messages = build_prompt(question)
    return model.ask(system, messages)


# What the helpdesk receives. Every reply passes the contract check first; one that fails never reaches the helpdesk,
# and a safe hand-over to a colleague goes instead. (The checks in checks.py test this on recorded questions; this is
# the same check, in front of every live answer.)
SAFE = {"answer": "Thank you for your message. A colleague will reply to you by email.", "category": "other", "needs_human": True, "sources": []}


def reply(question):
    raw, _ = run(question)
    data, problem = contract.read(raw)
    if data is None:
        return dict(SAFE), f"(rejected by the contract check: {problem}; a colleague takes over)"
    return data, "(passed the contract check)"
