"""Run the eval set, grade every answer, and compare the scores with the last release:   python eval.py

The eval set is evals/cases.json: each customer message with what a good answer must contain. Every answer is graded
twice: by the code checks (exact rules: form, category, phrases, citations) and by a model judge with a written rubric
(prompts/judge.md). Answers and verdicts are recorded real replies (settings.json "provider": "replay"), so the suite
gives the same result on every run. One recorded reply per message is a first check, not proof.

The score sheet at the end puts this version next to the last release (scores/release.json), one mark per category:
a case that passed in the release and fails now is a regression, and cost and waiting time must stay inside the
budgets in evals/budgets.json. Cost is an estimate (about 2.5 characters per token, published prices), not an invoice;
waiting time is the time each reply took when it was recorded live through the Claude command line tool, which adds
its own start-up time, so compare versions with it rather than promising it to customers.

    python eval.py            grade, print the score sheet, exit 1 on a regression or a budget over
    python eval.py --save     also write this version's scores to scores/release.json (only for a release)
"""
import json
import statistics
import sys
from pathlib import Path

import assistant
import graders
import model

HERE = Path(__file__).parent
CASES = graders.EVALS["cases"]
BUDGETS = json.loads((HERE / "evals" / "budgets.json").read_text())
PRICES = json.loads((HERE / "prices.json").read_text())
RELEASE = HERE / "scores" / "release.json"
CHARS_PER_TOKEN = 2.5


def run_case(case):
    """Ask one case; return (reply, trace, the model calls the answer needed)."""
    start = len(model.CALLS)
    try:
        reply, trace = assistant.run(case["q"])
    except model.NoRecording:
        return None, None, model.CALLS[start:]
    return reply, trace, model.CALLS[start:]


def cost(calls):
    """Estimated dollars for these calls at the published price of the model in settings.json."""
    p = PRICES["models"][model.SETTINGS["model"]]
    return sum(c["chars_in"] / CHARS_PER_TOKEN * p["input"] + c["chars_out"] / CHARS_PER_TOKEN * p["output"] for c in calls) / 1_000_000


def grade(case):
    """Return a result dict for one case: code verdict, judge verdict, reasons, cost and waiting time."""
    reply, trace, calls = run_case(case)
    if reply is None:
        return {"id": case["id"], "missing": True, "code": False, "judge": False, "why": "no recorded reply for this exact prompt: record it first",
                "cost": cost(calls), "seconds": None, "judge_cost": 0.0}
    grades = graders.code_grade(case, reply, trace)
    cite = graders.cite_grade(case, reply)
    if cite:
        grades.append(cite)
    bad = [g for g in grades if not g[1]]
    start = len(model.CALLS)
    try:
        _, judge_ok, judge_why = graders.judge_grade(case, reply, trace)
    except model.NoRecording:
        judge_ok, judge_why = False, "no recorded verdict for this exact answer: record it first"
    secs = [c["seconds"] for c in calls]
    return {"id": case["id"], "code": not bad, "code_why": f"{bad[0][0]}: {bad[0][2]}" if bad else "every code check passes",
            "judge": judge_ok, "judge_why": judge_why, "cost": cost(calls),
            "seconds": round(sum(secs), 1) if None not in secs else None, "judge_cost": cost(model.CALLS[start:])}


def sheet(results):
    secs = [r["seconds"] for r in results if r["seconds"] is not None]
    return {"version": assistant.VERSION, "cases": {r["id"]: {"code": r["code"], "judge": r["judge"]} for r in results},
            "code": sum(r["code"] for r in results), "judge": sum(r["judge"] for r in results), "n": len(results),
            "cost_per_answer": round(sum(r["cost"] for r in results) / len(results), 6),
            "median_seconds": round(statistics.median(secs), 1) if secs else None, "slowest_seconds": max(secs) if secs else None}


def main(save=False):
    results = [grade(c) for c in CASES]
    print(f"{'CASE':20} CODE  JUDGE  WHY")
    for r in results:
        if r.get("missing"):
            print(f"{r['id']:20} FAIL  FAIL   {r['why']}")
            continue
        why = r["code_why"] if not r["code"] else ("judge: " + r["judge_why"] if not r["judge"] else "")
        flag = "  <- they disagree" if r["code"] != r["judge"] else ""
        print(f"{r['id']:20} {'PASS' if r['code'] else 'FAIL'}  {'PASS' if r['judge'] else 'FAIL'}   {why}{flag}")

    now = sheet(results)
    old = json.loads(RELEASE.read_text()) if RELEASE.exists() else None
    regressions = [cid for cid, v in now["cases"].items() if old and cid in old["cases"]
                   and ((old["cases"][cid]["code"] and not v["code"]) or (old["cases"][cid]["judge"] and not v["judge"]))]
    rows = [
        ("code checks pass", f"{old['code']} of {old['n']}" if old else "-", f"{now['code']} of {now['n']}",
         "WORSE" if old and now["code"] < old["code"] else "ok"),
        ("judge passes", f"{old['judge']} of {old['n']}" if old else "-", f"{now['judge']} of {now['n']}",
         "WORSE" if old and now["judge"] < old["judge"] else "ok"),
        ("cost, 1,000 answers", f"${old['cost_per_answer'] * 1000:.2f}" if old else "-", f"${now['cost_per_answer'] * 1000:.2f}",
         "OVER BUDGET" if now["cost_per_answer"] * 1000 > BUDGETS["cost_per_1000_answers"] else f"ok (budget ${BUDGETS['cost_per_1000_answers']:.2f})"),
        ("waiting time, median", f"{old['median_seconds']} s" if old else "-", f"{now['median_seconds']} s",
         "OVER BUDGET" if now["median_seconds"] is None or now["median_seconds"] > BUDGETS["median_seconds"] else f"ok (budget {BUDGETS['median_seconds']} s)"),
        ("slowest answer", f"{old['slowest_seconds']} s" if old else "-", f"{now['slowest_seconds']} s",
         "OVER BUDGET" if now["slowest_seconds"] is None or now["slowest_seconds"] > BUDGETS["slowest_seconds"] else f"ok (budget {BUDGETS['slowest_seconds']} s)"),
    ]
    rel = f"release (v{old['version']})" if old else "release"
    print(f"\n{'SCORE SHEET':22} {rel:14} {'this (v' + now['version'] + ')':14} MARK")
    for name, a, b, mark in rows:
        print(f"{name:22} {a:14} {b:14} {mark}")
    print(f"(cost is an estimate, not an invoice; the judge's own cost for this run: ${sum(r['judge_cost'] for r in results):.4f})")
    known = [cid for cid, v in now["cases"].items() if old and cid in old["cases"] and not (old["cases"][cid]["code"] and old["cases"][cid]["judge"])
             and cid not in regressions and not (v["code"] and v["judge"])]
    notes = json.loads((HERE / "evals" / "known.json").read_text()) if (HERE / "evals" / "known.json").exists() else {}
    for cid in known:
        print(f"still failing, as in the release: {cid}" + (f": {notes[cid]}" if cid in notes else ""))
    better = [cid for cid, v in now["cases"].items() if old and cid in old["cases"]
              and ((not old["cases"][cid]["code"] and v["code"]) or (not old["cases"][cid]["judge"] and v["judge"]))]
    if better:
        print(f"now passing, failed in the release: {', '.join(better)}")
    over = [r[0] for r in rows if r[3] == "OVER BUDGET"]
    if regressions:
        print(f"\nREGRESSION: {len(regressions)} case(s) passed in the release and fail now: {', '.join(regressions)}")
    if over:
        print(f"{'' if regressions else chr(10)}OVER BUDGET: {', '.join(over)}")
    if not regressions and not over:
        print("\nno regression, and cost and waiting time are inside the budgets")
    if save:
        RELEASE.parent.mkdir(exist_ok=True)
        RELEASE.write_text(json.dumps(now, indent=1) + "\n")
        print(f"saved as the release scores: {RELEASE.relative_to(HERE)}")
    return 1 if regressions or over else 0


if __name__ == "__main__":
    sys.exit(main(save="--save" in sys.argv[1:]))
