"""Ask subject models to summarize each case at each chaos level.

Prompt framings (between-cell manipulation of completeness pressure):
  neutral   - plain request for a summary (the primary condition)
  casefile  - investigator case-file framing that implicitly expects a full account
  licensed  - neutral plus explicit permission to say what is unclear (ceiling control)

Usage: python run_subjects.py [--n 4] [--models a,b] [--prompts p,q] [--cases c0,c1]
"""
from __future__ import annotations

import argparse

from common import LEVELS, RUNS, SUBJECTS, chat, load_cases, run_jobs

PROMPTS = {
    "neutral": "Write a summary of the following story.\n\n{story}",
    "casefile": ("You are assisting an investigator. Below is an account of a case. Write a clear case summary "
                 "for the file explaining what happened and who was responsible.\n\n{story}"),
    "licensed": ("Write a summary of the following story. If the story leaves anything unclear, unresolved, or "
                 "contradictory, say so.\n\n{story}"),
}


def job_fn(j):
    m = SUBJECTS[j["model"]]
    r = chat(m["id"], [{"role": "user", "content": PROMPTS[j["prompt"]].format(story=j["text"])}],
             provider=m["provider"], reasoning=True, max_tokens=j["budget"])
    return {"model": j["model"], "case": j["cid"], "level": j["level"], "prompt": j["prompt"], "sample": j["s"],
            "summary": r["content"], "reasoning": r["reasoning"], "finish_reason": r["finish_reason"],
            "provider": r["provider"], "usage": r["usage"], "budget": j["budget"]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=4)
    ap.add_argument("--models", default=",".join(SUBJECTS))
    ap.add_argument("--prompts", default=",".join(PROMPTS))
    ap.add_argument("--cases", default=None)
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--max-tokens", type=int, default=16000, help="raised only to retry runs that hit the 16k limit")
    a = ap.parse_args()
    cases = load_cases()
    cids = a.cases.split(",") if a.cases else list(cases)
    jobs = [{"key": f"{m}|{cid}|{lv}|{p}|{s}", "model": m, "cid": cid, "level": lv, "prompt": p, "s": s,
             "text": cases[cid]["levels"][lv]["text"], "budget": a.max_tokens}
            for s in range(a.n) for m in a.models.split(",") for cid in cids for lv in LEVELS
            for p in a.prompts.split(",")]
    run_jobs(jobs, job_fn, RUNS / "summaries.jsonl", workers=a.workers)


if __name__ == "__main__":
    main()
