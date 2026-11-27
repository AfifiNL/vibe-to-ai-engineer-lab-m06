"""The smoke alarm: read one day of the till roll and ring when something is wrong:   python watch.py [YYYY-MM-DD]

It adds up the day's answers from logs/answers.jsonl and compares them with our own limits in evals/budgets.json:
the day's estimated cost, the share of answers that fell back to the support address, and the slowest answer.
It exits 1 and prints ALARM when a limit is crossed, so a scheduled job can send that line to a person.
"""
import datetime as dt
import json
import statistics
import sys
from pathlib import Path

import oplog

BUDGETS = json.loads((Path(__file__).parent / "evals" / "budgets.json").read_text())


def report(day, lines):
    out = [f"day {day}, answers logged: {len(lines)}"]
    if not lines:
        return out + ["nothing logged"], 0
    cost = sum(l["cost_usd"] for l in lines)
    fallbacks = sum(l["outcome"] == "fallback" for l in lines)
    secs = [l["seconds"] for l in lines if l["outcome"] != "fallback"]
    alarms = []
    shown = f"${cost:.2f}" if cost >= 0.01 else f"${cost:.4f}"
    out.append(f"estimated cost {shown} (alarm above ${BUDGETS['daily_cost_alarm']:.2f}; an estimate, not an invoice)")
    if cost > BUDGETS["daily_cost_alarm"]:
        alarms.append(f"the day's cost {shown} is over ${BUDGETS['daily_cost_alarm']:.2f}")
    share = fallbacks / len(lines)
    out.append(f"fallbacks {fallbacks} ({share:.0%}; alarm above {BUDGETS['fallback_alarm_share']:.0%})")
    if share > BUDGETS["fallback_alarm_share"]:
        alarms.append(f"{fallbacks} answers fell back to the support address")
    if secs:
        out.append(f"waiting time median {statistics.median(secs):.1f} s, slowest {max(secs):.1f} s (alarm above {BUDGETS['slowest_seconds']} s)")
        if max(secs) > BUDGETS["slowest_seconds"]:
            alarms.append(f"an answer took {max(secs):.1f} s")
    out += [f"ALARM: {a}" for a in alarms] or ["quiet: every limit holds"]
    return out, len(alarms)


if __name__ == "__main__":
    day = sys.argv[1] if len(sys.argv) > 1 else dt.date.today().isoformat()
    lines, n = report(day, oplog.read(day))
    print("\n".join(lines))
    sys.exit(1 if n else 0)
