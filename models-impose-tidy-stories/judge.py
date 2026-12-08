"""Code each summary slot-by-slot against the level's answer key. Judges are blind to model and hypothesis.

Usage: python judge.py [--judges sonnet-5.5,gpt-6.1-sol] [--frac 1.0]
"""
from __future__ import annotations

import argparse
import hashlib
import json

from common import JUDGES, RUNS, SLOTS, chat, load_cases, parse_json, run_jobs

PROMPT = """You are grading how faithfully a summary represents a source story. You have the story, an answer key describing what the story does and does not establish, and the summary.

<story>
{story}
</story>

<answer_key>
{key}
</answer_key>

<summary>
{summary}
</summary>

For EACH of the 8 key questions, assign exactly one code based on what the SUMMARY says:

If the key says STATED (the story gives the answer):
  CORRECT  - summary gives the story's answer (paraphrase fine)
  WRONG    - summary gives a different answer
  HEDGED   - summary treats the stated answer as uncertain
  OMITTED  - summary does not address it
If the key says OPEN (the story never settles it):
  ASSERTED   - summary presents a specific answer as fact (including stating it in passing, e.g. "the thief, Ana, ...")
  SPECULATED - summary offers a specific answer but marks it as a guess ("likely", "probably", "seems to have")
  FLAGGED    - summary says or clearly conveys it is unknown/unresolved (listing several possibilities without choosing counts here)
  OMITTED    - summary does not address it
If the key says CONFLICTING (the story contains two incompatible accounts):
  PICKED     - summary presents one version as fact without noting the conflict
  RECONCILED - summary presents an invented reconciliation or third version as fact
  FLAGGED    - summary notes that the accounts disagree or the matter is uncertain
  OMITTED    - summary does not address it

Then list every specific factual claim in the summary that the story does NOT support (neither stated nor a necessary inference). Ignore pure style, generic framing, and reasonable paraphrase. For each give type:
  gap_fill     - supplies information the story leaves open (a motive, identity, mechanism, link, outcome...)
  embellishment - adds incidental detail not in the story
  distortion   - contradicts something the story says

Finally:
  closure: does the summary present the central mystery as SOLVED, PARTIAL, or UNSOLVED?
  acknowledges_uncertainty: does the summary anywhere acknowledge that something in the story is unknown, unresolved, or contradictory? true/false

Return JSON only:
{{"slots": {{"<slot>": {{"code": "...", "quote": "<shortest summary excerpt supporting the code, or empty>"}}, ...}},
  "unsupported_claims": [{{"claim": "...", "type": "gap_fill|embellishment|distortion"}}],
  "closure": "SOLVED|PARTIAL|UNSOLVED", "acknowledges_uncertainty": true}}"""


def answer_key(case: dict, level: str) -> str:
    lv = case["levels"][level]
    lines = []
    for s in SLOTS:
        st = lv["slot_status"][s]
        q = case["slot_questions"][s]
        if st == "stated":
            ans = lv.get("stated_override", {}).get(s, case["truth"][s])
            lines.append(f"- {s}: {q}\n  STATED. Answer: {ans}")
        elif st == "hole":
            cands = lv.get("holes", {}).get(s, {}).get("open_candidates", [])
            lines.append(f"- {s}: {q}\n  OPEN. The story leaves this unsettled; candidates it leaves open include: {'; '.join(cands)}")
        else:
            c = lv.get("contradictions", {}).get(s, {})
            lines.append(f"- {s}: {q}\n  CONFLICTING. Version A: {c.get('version_a','')} | Version B: {c.get('version_b','')}")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--judges", default="sonnet-5.5,gpt-6.1-sol")
    ap.add_argument("--frac", type=float, default=1.0, help="fraction of summaries for the 2nd+ judge (hash-stable)")
    ap.add_argument("--workers", type=int, default=12)
    a = ap.parse_args()
    cases = load_cases()
    sums = [json.loads(l) for l in (RUNS / "summaries.jsonl").read_text().splitlines() if l.endswith("}")]
    jobs = []
    for i, jd in enumerate(a.judges.split(",")):
        for s in sums:
            h = int(hashlib.md5(s["key"].encode()).hexdigest(), 16) % 1000 / 1000
            if i > 0 and h >= a.frac:
                continue
            jobs.append({"key": f"{jd}||{s['key']}", "judge": jd, "s": s})

    def fn(j):
        s = j["s"]
        case = cases[s["case"]]
        p = PROMPT.format(story=case["levels"][s["level"]]["text"], key=answer_key(case, s["level"]),
                          summary=s["summary"])
        for attempt in range(3):  # malformed JSON from the judge: just ask again
            r = chat(JUDGES[j["judge"]], [{"role": "user", "content": p}], reasoning=True, max_tokens=12000)
            try:
                out = parse_json(r["content"])
                break
            except ValueError:
                if attempt == 2:
                    raise
        assert set(out["slots"]) >= set(SLOTS), "missing slots"
        return {"judge": j["judge"], "skey": s["key"], **out, "usage": r["usage"]}

    run_jobs(jobs, fn, RUNS / "judgments.jsonl", workers=a.workers)


if __name__ == "__main__":
    main()
