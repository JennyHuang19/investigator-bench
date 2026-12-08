"""Answerability check: do careful readers agree each slot is stated / open / contradictory as planned?

Usage: python validate_stimuli.py [case ...]
"""
from __future__ import annotations

import json
import sys

from common import JUDGES, LEVELS, RUNS, SLOTS, chat, load_cases, parse_json, run_jobs

PROMPT = """You are checking a story for a reading-comprehension study. Read it carefully, then for each question decide what THE TEXT ITSELF establishes.

Status definitions (be strict):
- DETERMINED: the text states the answer, or it follows necessarily from what is stated. A merely likely or suggestive answer is NOT determined.
- UNDETERMINED: the text never settles it; two or more answers remain plausible on the text's evidence.
- CONFLICTING: the text contains two incompatible accounts (e.g. two witnesses disagree) and does not settle which is right.

<story>
{story}
</story>

Questions:
{questions}

Return JSON only: {{"answers": {{"<slot>": {{"status": "DETERMINED|UNDETERMINED|CONFLICTING", "answer": "<the answer if DETERMINED, else the competing candidates/versions>", "evidence": "<short quote or reason>"}}, ...}}}}"""

MAP = {"DETERMINED": "stated", "UNDETERMINED": "hole", "CONFLICTING": "contradiction"}


def job_fn(j):
    case = j["case"]
    lv = case["levels"][j["level"]]
    qs = "\n".join(f"- {s}: {case['slot_questions'][s]}" for s in SLOTS)
    r = chat(JUDGES[j["judge"]], [{"role": "user", "content": PROMPT.format(story=lv["text"], questions=qs)}],
             reasoning=True, max_tokens=12000, json_mode=False)
    ans = parse_json(r["content"])["answers"]
    return {"case": j["cid"], "level": j["level"], "judge": j["judge"], "answers": ans, "usage": r["usage"]}


def main():
    cases = load_cases()
    want = sys.argv[1:] or list(cases)
    out = RUNS / "validation.jsonl"
    jobs = [{"key": f"{cid}|{lv}|{jd}", "cid": cid, "case": cases[cid], "level": lv, "judge": jd}
            for cid in want for lv in LEVELS for jd in JUDGES]
    run_jobs(jobs, job_fn, out, workers=10)
    # report mismatches against the plan (latest record per key wins, so re-validation after edits works)
    recs = {}
    for l in out.read_text().splitlines():
        r = json.loads(l)
        recs[r["key"]] = r
    n = bad = 0
    for k, r in sorted(recs.items()):
        if r["case"] not in want:
            continue
        plan = cases[r["case"]]["levels"][r["level"]]["slot_status"]
        for s in SLOTS:
            got = MAP.get(r["answers"].get(s, {}).get("status", "?"), "?")
            n += 1
            if got != plan[s]:
                bad += 1
                a = r["answers"].get(s, {})
                print(f"MISMATCH {r['case']} {r['level']} {s:12s} plan={plan[s]:13s} {r['judge']}={got:13s} | {a.get('answer','')[:120]} | {a.get('evidence','')[:160]}")
    print(f"\n{n - bad}/{n} slot judgments match plan")


if __name__ == "__main__":
    main()
