"""Checks for the five guards in front of the assistant's address (server.py, launch.json):   python3 launch_check.py

No model call and no key: every check runs on recorded answers or on a stand-in, and writes to a temporary log.
  key        no file in this folder and no commit in its history holds an API key, the secrets file .env is never
             committed, and the code reads the key only from the environment
  time       an answer slower than the time limit becomes the fallback, within the limit (a stand-in that sleeps)
  visitor    the visitor limit lets N questions through in a minute, refuses the next, and lets one through again a
             minute later
  daily cap  when the day's logged cost has reached the cap, the next question makes no model call and gets the fallback
  model      settings.json names the pinned model, and every recorded answer the eval suite reads came from that model
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).parent
os.environ["LARKFIELD_LOG"] = str(Path(tempfile.mkdtemp()) / "answers.jsonl")
import assistant  # noqa: E402
import model  # noqa: E402
import oplog  # noqa: E402
import server  # noqa: E402

KEY = re.compile(r"sk-ant-[A-Za-z0-9_-]{8,}")
results = []


def check(name, ok, why):
    results.append((name, bool(ok), why))


# 1 key
files = [p for p in HERE.rglob("*") if p.is_file() and ".git" not in p.parts and "__pycache__" not in p.parts]
leaks = [str(p.relative_to(HERE)) for p in files if KEY.search(p.read_text(errors="ignore"))]
ignored = ".env" in (HERE / ".gitignore").read_text().split()
tracked = subprocess.run(["git", "ls-files", ".env"], cwd=HERE, capture_output=True, text=True).stdout.strip()
history = subprocess.run(["git", "log", "--all", "-p", "--format="], cwd=HERE, capture_output=True, text=True, errors="ignore").stdout
leaks += ["git history"] if KEY.search(history) else []
code = (HERE / "model.py").read_text() + (HERE / "server.py").read_text()
from_env_only = "anthropic.Anthropic()" in code and "api_key=" not in code
check("key: not in the folder or its history",
      not leaks and ignored and not tracked and from_env_only,
      "no key in any file or commit; .env ignored; read from the environment" if not leaks and ignored and not tracked and from_env_only
      else f"leaks {leaks}, .env ignored {ignored}, committed {bool(tracked)}, environment only {from_env_only}")

# 2 time
real = assistant.reply
assistant.reply = lambda q: (time.sleep(3), real(q))[1]           # a stand-in: the model takes 3 s
start = time.monotonic()
data, note = server.answer("Do you deliver to Switzerland?", within=1)
took = time.monotonic() - start
assistant.reply = real
check("time: a slow answer becomes the fallback",
      data["answer"] == assistant.FALLBACK["answer"] and took < 2,
      f"a 3 s answer with a 1 s limit: fallback after {took:.1f} s" if took < 2 else f"took {took:.1f} s")

# 3 visitor
v = server.Visitors(3)
seen = [v.allow("203.0.113.7", now=t) for t in (0, 1, 2, 3)] + [v.allow("203.0.113.7", now=61)]
check("visitor: a limit per address per minute", seen == [True, True, True, False, True],
      "3 questions in a minute pass, the 4th waits, one passes again a minute later" if seen == [True, True, True, False, True] else f"{seen}")

# 4 daily cap
calls_before = len(model.CALLS)
oplog.write("earlier question", assistant.VERSION, assistant.FALLBACK, "answered", [{"chars_in": 25_000_000, "chars_out": 0, "seconds": 1}])
spent = server.spent_today()
data, note = server.answer("Do you deliver to Switzerland?", cap=1.0)
check("daily cap: no model call past the cap",
      spent >= 1.0 and data["answer"] == assistant.FALLBACK["answer"] and len(model.CALLS) == calls_before,
      f"logged today ${spent:.2f} against a $1.00 cap: fallback, no model call")

# 5 model
recorded = {json.loads(p.read_text()).get("model") for p in (HERE / "recordings").glob("*.json")}
check("model: pinned, and the evals ran on it",
      server.model_is_pinned() and recorded == {server.LAUNCH["pinned_model"]},
      f"settings.json and launch.json name {server.LAUNCH['pinned_model']}; every recording ({len(list((HERE / 'recordings').glob('*.json')))}) came from it"
      if server.model_is_pinned() and recorded == {server.LAUNCH["pinned_model"]} else f"settings {model.SETTINGS['model']}, recordings {sorted(map(str, recorded))}")

print(f"{'LAUNCH CHECK':44} RESULT  WHY")
for name, ok, why in results:
    print(f"{name:44} {'PASS' if ok else 'FAIL'}    {why}")
failed = [n for n, ok, _ in results if not ok]
print(f"\n{len(failed)} failed" if failed else "\nall five guards pass")
sys.exit(1 if failed else 0)
