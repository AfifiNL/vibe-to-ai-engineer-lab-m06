"""The assistant behind a real address on this computer, with a plain chat page:   python3 server.py

Open http://127.0.0.1:8765 in a browser. Every question goes to assistant.reply(): the same code and the same checks
as the release checklist. Only the door is new. Five guards stand in front of it (launch.json; launch_check.py checks
each one):

  1 key        a live model key is read from the environment (ANTHROPIC_API_KEY), never from a file in this folder
  2 time       an answer that takes longer than answer_within_seconds becomes the fallback (the support address);
               the slow call still finishes in the background, and is logged and billed
  3 visitor    at most questions_per_visitor_per_minute from one address; then a polite wait (HTTP 429)
  4 daily cap  when the day's estimated cost in the log reaches daily_cap_usd, no more model calls that day
  5 model      the server refuses to start unless settings.json names the pinned model, the one the evals ran on

By default the assistant replays recorded answers (settings.json, provider "replay"): no key and no bill. To answer
live, start it with LARKFIELD_PROVIDER=anthropic and your key in ANTHROPIC_API_KEY (pip install anthropic).
It listens on this computer only (127.0.0.1). Putting it on the internet needs more: see README.md.
"""
import collections
import datetime as dt
import json
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import assistant
import model
import oplog

HERE = Path(__file__).parent
LAUNCH = json.loads((HERE / "launch.json").read_text())
PAGE = (HERE / "web" / "chat.html").read_bytes()
WAIT = {"answer": "You have asked several questions in a short time. Please wait a minute, then ask again.",
        "category": "other", "needs_human": False, "sources": []}


def model_is_pinned():
    """Guard 5: the model in settings.json must be the pinned one."""
    return model.SETTINGS["model"] == LAUNCH["pinned_model"]


def spent_today(day=None):
    """Guard 4: the day's estimated cost, added up from the till roll (oplog.py)."""
    day = day or dt.date.today().isoformat()
    p = oplog.log_path()
    if not p.exists():
        return 0.0
    lines = [json.loads(l) for l in p.read_text().splitlines() if l.strip()]
    return sum(l["cost_usd"] for l in lines if l["time"].startswith(day))


class Visitors:
    """Guard 3: at most N questions per address in any 60 seconds."""
    def __init__(self, per_minute):
        self.per_minute, self.seen, self.lock = per_minute, collections.defaultdict(collections.deque), threading.Lock()

    def allow(self, who, now=None):
        now = time.monotonic() if now is None else now
        with self.lock:
            q = self.seen[who]
            while q and now - q[0] >= 60:
                q.popleft()
            if len(q) >= self.per_minute:
                return False
            q.append(now)
            return True


def answer(question, within=None, cap=None):
    """Guards 2 and 4 around assistant.reply(): returns (answer object, what happened)."""
    within = LAUNCH["answer_within_seconds"] if within is None else within
    cap = LAUNCH["daily_cap_usd"] if cap is None else cap
    if spent_today() >= cap:
        data = dict(assistant.FALLBACK)
        oplog.write(question, assistant.VERSION, data, "cap", [])
        return data, f"daily cap of ${cap:.2f} reached: no model call, the customer gets the support address"
    box = {}
    worker = threading.Thread(target=lambda: box.update(result=assistant.reply(question)), daemon=True)
    worker.start()
    worker.join(within)
    if worker.is_alive():
        data = dict(assistant.FALLBACK)
        oplog.write(question, assistant.VERSION, data, "timeout", [])
        return data, f"no answer within {within} s: the customer gets the support address"
    return box["result"]


VISITORS = Visitors(LAUNCH["questions_per_visitor_per_minute"])


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, kind="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/":
            return self._send(200, PAGE, "text/html; charset=utf-8")
        self._send(404, {"error": "not found"})

    def do_POST(self):
        if self.path != "/ask":
            return self._send(404, {"error": "not found"})
        if not VISITORS.allow(self.client_address[0]):
            return self._send(429, {**WAIT, "note": "visitor limit"})
        try:
            question = str(json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0)) or 0))["question"])[:1000]
        except (ValueError, KeyError, TypeError):
            return self._send(400, {"error": "send {\"question\": \"...\"}"})
        data, note = answer(question)
        self._send(200, {"answer": data["answer"], "needs_human": data["needs_human"], "note": note})

    def log_message(self, *args):                       # the till roll is the log; no customer words on the console
        pass


if __name__ == "__main__":
    if not model_is_pinned():
        sys.exit(f"refusing to start: settings.json names {model.SETTINGS['model']!r}, launch.json pins "
                 f"{LAUNCH['pinned_model']!r}. Run the eval suite on a new model before you pin it.")
    where = f"http://{LAUNCH['host']}:{LAUNCH['port']}"
    print(f"Larkfield assistant at {where} (provider {model.SETTINGS['provider']}, model {model.SETTINGS['model']}); Ctrl+C stops it")
    ThreadingHTTPServer((LAUNCH["host"], LAUNCH["port"]), Handler).serve_forever()
