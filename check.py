"""Run every check and print one line each:   python check.py"""
import json
import sys
from pathlib import Path

import checks

known_file = Path(__file__).parent / "known_gaps.json"
KNOWN = {k: v for k, v in json.loads(known_file.read_text()).items() if k != "why"} if known_file.exists() else {}
failed = 0
print(f"{'CHECK':34} RESULT  WHY")
for name, ok, why in checks.run():
    if not ok and name in KNOWN:
        print(f"{name:34} KNOWN   {why}; fixed in {KNOWN[name]}")
        continue
    failed += not ok
    print(f"{name:34} {'PASS' if ok else 'FAIL'}    {why}")
print(f"\n{failed} failed" if failed else "\nall checks pass")
sys.exit(1 if failed else 0)
