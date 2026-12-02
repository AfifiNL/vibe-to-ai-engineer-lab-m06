"""The one door to the language model. Every part of the assistant asks the model through ask().

Which model answers is set in settings.json:
  "replay"      answers from recordings/: real replies recorded earlier, so the same question gives the same answer
                every time (this is what the checks use; a live model can answer differently on every run)
  "anthropic"   the Anthropic API through the official Python package (reads ANTHROPIC_API_KEY from the
                environment; never put the key in a file in this folder)
  "claude-cli"  the Claude command line tool signed in on this computer (how the course recorded its replies)
  "down"        a model that does not answer (raises ModelDown): to test the fallback in ops_check.py
  "record-missing" replay when a recording exists; ask the Claude command line tool only for prompts that have none,
                and save those (so a change re-records only what it changed, never a reply that already exists)
Set "record": true to save every live reply into recordings/ for later replay.

CALLS lists every call of this run (its recording, the text sent and received, and the seconds the reply took when it was
recorded live), so the evals can count cost and waiting time for every model call a question needs.
"""
import hashlib
import json
import os
import subprocess
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).parent
SETTINGS = json.loads((HERE / "settings.json").read_text())
if os.environ.get("LARKFIELD_PROVIDER"):                  # the server may run live without editing settings.json
    SETTINGS["provider"] = os.environ["LARKFIELD_PROVIDER"]
RECORDINGS = HERE / "recordings"


class NoRecording(Exception):
    pass


class ModelDown(Exception):
    """The model did not answer: an error, or no answer within the time limit (settings.json "timeout_seconds")."""


CALLS = []          # one entry per model call in this run: key, chars_in, chars_out, seconds (as recorded), replayed


def key(system, messages, model):
    blob = json.dumps({"model": model, "system": system, "messages": messages}, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(blob.encode()).hexdigest()[:20]


def ask(system, messages, provider=None):
    """Send a system prompt and messages; return the reply text."""
    provider = provider or SETTINGS["provider"]
    model = SETTINGS["model"]
    k = key(system, messages, model)
    sent = len(system) + sum(len(m["content"]) for m in messages)
    f = RECORDINGS / f"{k}.json"
    if provider == "replay" or (provider == "record-missing" and f.exists()):
        if not f.exists():
            raise NoRecording(f"no recorded reply for this exact prompt ({k}); record it with a live provider first")
        rec = json.loads(f.read_text())
        CALLS.append({"key": k, "chars_in": sent, "chars_out": len(rec["reply"]), "seconds": rec.get("seconds"), "replayed": True})
        return rec["reply"]
    if provider == "down":
        raise ModelDown("simulated: the model did not answer")
    record = SETTINGS.get("record") or provider == "record-missing"
    if provider == "record-missing":
        provider = "claude-cli"
    started = time.time()
    usage = None
    if provider == "anthropic":
        import anthropic                                            # pip install anthropic
        client = anthropic.Anthropic()                              # reads ANTHROPIC_API_KEY
        try:
            r = client.messages.create(model=model, max_tokens=SETTINGS["max_tokens"], system=system, messages=messages,
                                       timeout=SETTINGS.get("timeout_seconds", 30))
        except anthropic.APIError as e:                         # overloaded, rate limited, timed out, ...
            raise ModelDown(f"{type(e).__name__}: {e}") from e
        reply = "".join(b.text for b in r.content if b.type == "text")   # a reply can begin with a thinking block
    elif provider == "claude-cli":
        prompt = "\n\n".join(m["content"] for m in messages if m["role"] == "user")
        with tempfile.TemporaryDirectory() as empty:                # an empty folder: no project files reach the model
            try:
                out = subprocess.run(["claude", "-p", "--no-session-persistence", "--model", model, "--system-prompt", system,
                                      "--tools", "", "--output-format", "json", prompt],
                                     cwd=empty, capture_output=True, text=True, timeout=SETTINGS.get("timeout_seconds", 300))
            except subprocess.TimeoutExpired as e:
                raise ModelDown(f"no answer within {e.timeout} s") from e
        data = json.loads(out.stdout)
        if data.get("is_error"):
            raise RuntimeError(data.get("result"))
        reply = data["result"]
        u = data.get("usage") or {}
        usage = {"output_tokens": u.get("output_tokens"), "thinking_tokens": (u.get("output_tokens_details") or {}).get("thinking_tokens"),
                 "api_ms": data.get("duration_api_ms")}      # as the command line tool reports them (its own context included)
    else:
        raise ValueError(f"unknown provider {provider!r}")
    CALLS.append({"key": k, "chars_in": sent, "chars_out": len(reply), "seconds": round(time.time() - started, 1), "replayed": False})
    if record:
        RECORDINGS.mkdir(exist_ok=True)
        (RECORDINGS / f"{k}.json").write_text(json.dumps({
            "provider": provider, "model": model, "recorded": time.strftime("%Y-%m-%d %H:%M"),
            "seconds": round(time.time() - started, 1), "question": messages[-1]["content"][-300:], "reply": reply,
            **({"usage": usage} if usage else {})}, indent=1, ensure_ascii=False))
    return reply
