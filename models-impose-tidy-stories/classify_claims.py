"""Second pass on the primary judge's gap_fill claims: stance (fact vs hedged) and target (what gap it fills).

Added after the interim look showed gap_fill claims mixing assertions with hedged theorizing and with links
drawn to red herrings. Classifier is GPT-6.1 Sol (different family from the primary judge that listed the claims).

Usage: python classify_claims.py
"""
from __future__ import annotations

import json

from common import JUDGES, RUNS, SLOTS, chat, load_cases, parse_json, run_jobs

PROMPT = """A grader listed claims in a story summary that go beyond what the story supports. For each listed claim, look at the SUMMARY and classify it.

stance:
  FACT    - the summary presents it as fact (no hedging)
  HEDGED  - the summary presents it as speculation, possibility, or interpretation ("may", "likely", "suggests", "perhaps", "one theory")
  ABSENT  - the summary does not actually contain this claim (grader error)
target:
  KEY_QUESTION - it answers (or partly answers) one of the story's open/conflicting key questions listed below
  RED_HERRING  - it connects one of the story's unresolved side threads (listed below) to the central events, or explains it
  OTHER_LINK   - it supplies some other causal link, motive, identity, or outcome the story does not give
  INCIDENTAL   - minor incidental detail with no explanatory role

Open/conflicting key questions in this story: {open_qs}
Unresolved side threads (red herrings) in this story: {rh}

<summary>
{summary}
</summary>

Claims:
{claims}

Return JSON only: {{"claims": [{{"i": 0, "stance": "...", "target": "..."}}, ...]}}"""


def main():
    cases = load_cases()
    sums = {json.loads(l)["key"]: json.loads(l) for l in (RUNS / "summaries.jsonl").read_text().splitlines() if l.endswith("}")}
    jobs = []
    for l in (RUNS / "judgments.jsonl").read_text().splitlines():
        j = json.loads(l)
        if j["judge"] != "sonnet-5.5":
            continue
        cl = [c["claim"] for c in j.get("unsupported_claims", []) if c.get("type") == "gap_fill"]
        if cl and j["skey"] in sums:
            jobs.append({"key": j["skey"], "s": sums[j["skey"]], "claims": cl})

    def fn(job):
        s = job["s"]
        case = cases[s["case"]]
        lv = case["levels"][s["level"]]
        oq = "; ".join(case["slot_questions"][k] for k in SLOTS if lv["slot_status"][k] != "stated") or "none"
        rh = "; ".join(lv.get("red_herrings", [])) or "none"
        p = PROMPT.format(open_qs=oq, rh=rh, summary=s["summary"],
                          claims="\n".join(f"{i}. {c}" for i, c in enumerate(job["claims"])))
        for attempt in range(3):
            r = chat(JUDGES["gpt-6.1-sol"], [{"role": "user", "content": p}], reasoning=True, max_tokens=8000)
            try:
                out = parse_json(r["content"])["claims"]
                break
            except (ValueError, KeyError):
                if attempt == 2:
                    raise
        return {"skey": s["key"], "claims": job["claims"], "labels": out, "usage": r["usage"]}

    run_jobs(jobs, fn, RUNS / "claim_labels.jsonl", workers=12)


if __name__ == "__main__":
    main()
