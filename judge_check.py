"""Check the judge before trusting it:   python judge_check.py

Grades the examples in evals/judge_examples.json (answers with our own verdict) with the code checks and with the model
judge, and counts how often each agrees with our verdict. The judge's verdicts are recorded replies. This is a report,
not a gate: it exits 0 and lists every example where the judge disagrees with us, so a person reads those first.
"""
import json
import sys

import assistant
import graders
import model

CASES = {c["id"]: c for c in graders.EVALS["cases"]}
EXAMPLES = json.loads((graders.HERE / "evals" / "judge_examples.json").read_text())["examples"]


def as_reply(case, answer):
    """Wrap a written answer in the helpdesk form, so the code checks read it like a real reply."""
    return json.dumps({"answer": answer, "category": case.get("category") or (case.get("category_any") or ["other"])[0],
                       "needs_human": case["kind"] == "not-in-docs", "sources": [case["source"]] if case.get("source") else []})


def main():
    code_agree = judge_agree = 0
    disagree = []
    print(f"{'EXAMPLE':22} OURS  CODE  JUDGE")
    for ex in EXAMPLES:
        case = CASES[ex["case"]]
        if ex["written"]:
            reply, trace = as_reply(case, ex["answer"]), {"tool_calls": [], "approvals": []}
        else:                                       # a real recorded answer: ask the case again (replayed)
            reply, trace = assistant.run(case["q"])
        code = all(ok for _, ok, _ in graders.code_grade(case, reply, trace))
        try:
            _, judge, _ = graders.judge_grade(case, reply, trace if not ex["written"] else None)
            judge_txt = "PASS" if judge else "FAIL"
        except model.NoRecording:
            judge, judge_txt = None, "none (not recorded)"
        person = ex["ours"] == "PASS"
        code_agree += code == person
        judge_agree += judge == person
        if judge is not None and judge != person:
            disagree.append(ex["id"])
        print(f"{ex['id']:22} {ex['ours']:4}  {'PASS' if code else 'FAIL'}  {judge_txt}")
    n = len(EXAMPLES)
    print(f"\nthe code checks agree with our verdict on {code_agree} of {n}; the judge on {judge_agree} of {n}")
    if disagree:
        print(f"read these first, the judge disagrees with us: {', '.join(disagree)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
