"""Print a stratified random sample of primary-judge codes on non-stated slots for hand auditing.

Usage: python audit_sample.py [n_per_code] [seed]
"""
from __future__ import annotations

import json
import random
import sys

from common import RUNS, load_cases
from judge import answer_key

n = int(sys.argv[1]) if len(sys.argv) > 1 else 5
rng = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 1)
cases = load_cases()
sums = {json.loads(l)["key"]: json.loads(l) for l in (RUNS / "summaries.jsonl").read_text().splitlines() if l.endswith("}")}
items = {}
for l in (RUNS / "judgments.jsonl").read_text().splitlines():
    j = json.loads(l)
    if j["judge"] != "sonnet-5.5":
        continue
    s = sums[j["skey"]]
    st = cases[s["case"]]["levels"][s["level"]]["slot_status"]
    for sl, v in j["slots"].items():
        if st.get(sl, "stated") != "stated":
            items.setdefault(v["code"], []).append((s, sl, v))
for code, lst in sorted(items.items()):
    for s, sl, v in rng.sample(lst, min(n, len(lst))):
        key = [b for b in answer_key(cases[s["case"]], s["level"]).split("\n- ") if b.lstrip("- ").startswith(sl + ":")]
        print(f"=== JUDGE={code} | {s['key']} | slot={sl}\nKEY: {key[0] if key else ''}\nJUDGE QUOTE: {v.get('quote','')}\n--- SUMMARY ---\n{s['summary']}\n")
