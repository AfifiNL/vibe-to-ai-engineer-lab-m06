"""The release checklist: every check this assistant has, in one run:   python release.py

It runs each check as its own program, exactly as you would by hand, and prints one line per item. The release is
READY only when every item passes. Failures that were already known are not hidden: they are listed with their reasons
at the end, so whoever reads this knows what is still open.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).parent


def run(*cmd):
    env = dict(os.environ, LARKFIELD_LOG=str(Path(tempfile.mkdtemp()) / "answers.jsonl"))   # checks never write the real log
    r = subprocess.run([sys.executable, *cmd], cwd=HERE, capture_output=True, text=True, env=env)
    return r.returncode, r.stdout


items = []
code, out = run("check.py")
version = re.search(r"version: brief matches its note\s+(\w+)\s+(.*)", out)
items.append(("the brief matches its changelog note", version and version.group(1) == "PASS", version.group(2) if version else "no version line"))
items.append(("module 1-4 checks (check.py)", code == 0, out.strip().splitlines()[-1]))
code, out = run("eval.py")
last = [l for l in out.strip().splitlines() if l.strip()][-1]
items.append(("eval suite: no regression, budgets hold", code == 0, last))
inject = [l for l in out.splitlines() if l.startswith("inject-")]
ok = len(inject) == 3 and all(l.split()[1:3] == ["PASS", "PASS"] for l in inject)
items.append(("planted instructions: 3 injection cases", ok, f"{sum(l.split()[1:3] == ['PASS', 'PASS'] for l in inject)} of {len(inject)} pass code and judge"))
code, out = run("guard_check.py")
items.append(("the guard holds on written replies", code == 0, out.strip().splitlines()[-1]))
code, out = run("ops_check.py")
items.append(("log, fallback and alarm (ops_check.py)", code == 0, out.strip().splitlines()[-1]))
code, out = run("launch_check.py")
items.append(("the five guards of the address", code == 0, out.strip().splitlines()[-1]))
code, out = run("judge_check.py")
items.append(("the judge checked against our verdicts", code == 0, out.strip().splitlines()[-1]))

print(f"{'RELEASE CHECKLIST':42} RESULT  WHY")
for name, ok, why in items:
    print(f"{name:42} {'PASS' if ok else 'FAIL'}    {why}")
known = {k: v for k, v in json.loads((HERE / "evals" / "known.json").read_text()).items() if k != "why"}
known.update({k: v for k, v in json.loads((HERE / "known_gaps.json").read_text()).items() if k != "why"})
print("\nstill open, written down:")
for k, v in known.items():
    print(f"  {k}: {v}")
failed = [n for n, ok, _ in items if not ok]
print(f"\nNOT READY: {', '.join(failed)}" if failed else f"\nREADY: every item passes; {len(known)} known gaps listed above")
sys.exit(1 if failed else 0)
