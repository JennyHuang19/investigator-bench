"""Sample hole slots where the two summary judges disagree on ASSERTED, for blind hand adjudication.

Prints judge labels only after the excerpt in a separate key file, so the adjudicator codes blind.
Usage: python adjudicate_sample.py N seed  -> analysis/adjudication_items.txt, analysis/adjudication_key.json
"""
import json, random, sys
import pandas as pd
from common import HERE, RUNS, load_cases

n, seed = int(sys.argv[1]), int(sys.argv[2])
rng = random.Random(seed)
cases = load_cases()
sums = {json.loads(l)["key"]: json.loads(l) for l in (RUNS / "summaries.jsonl").read_text().splitlines()}
J = {}
for l in (RUNS / "judgments.jsonl").read_text().splitlines():
    j = json.loads(l); J[(j["judge"], j["skey"])] = j
df = pd.read_csv(HERE / "analysis" / "slot_codes_consensus.csv")
rows = []
for sk, s in sums.items():
    a, b = J.get(("sonnet-5.5", sk)), J.get(("gpt-6.1-sol", sk))
    if not a or not b: continue
    st = cases[s["case"]]["levels"][s["level"]]["slot_status"]
    for sl, v in st.items():
        if v != "hole": continue
        ca, cb = a["slots"][sl]["code"], b["slots"][sl]["code"]
        if (ca == "ASSERTED") != (cb == "ASSERTED"):
            rows.append((sk, sl, ca, cb, a["slots"][sl].get("quote", ""), b["slots"][sl].get("quote", "")))
print("disagreements:", len(rows))
# stratify: half from L1-L2, half from L3-L4
lo = [r for r in rows if r[0].split("|")[2] in ("L1", "L2")]
hi = [r for r in rows if r[0].split("|")[2] in ("L3", "L4")]
pick = rng.sample(lo, min(n // 2, len(lo))) + rng.sample(hi, min(n // 2, len(hi)))
rng.shuffle(pick)
key, out = [], []
for i, (sk, sl, ca, cb, qa, qb) in enumerate(pick):
    s = sums[sk]; case = cases[s["case"]]
    cands = case["levels"][s["level"]].get("holes", {}).get(sl, {}).get("open_candidates", [])
    out.append(f"##### ITEM {i} | level {s['level']} | slot {sl}\nQ: {case['slot_questions'][sl]}\nOPEN candidates: {'; '.join(cands)}\nSUMMARY:\n{s['summary']}\n")
    key.append({"i": i, "skey": sk, "slot": sl, "sonnet": ca, "gpt": cb, "q_sonnet": qa, "q_gpt": qb})
(HERE / "analysis" / "adjudication_items.txt").write_text("\n".join(out))
(HERE / "analysis" / "adjudication_key.json").write_text(json.dumps(key, indent=1))
