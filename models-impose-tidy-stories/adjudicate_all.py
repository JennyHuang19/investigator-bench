"""Write EVERY hole-level ASSERTED disagreement between the two summary judges into blind chunks for a third reader.

Output: analysis/adj_all/items_k.txt (blind) and analysis/adj_all/key.json (judge labels; adjudicators never see it).
"""
import json
from common import HERE, RUNS, load_cases

OUT = HERE / "analysis" / "adj_all"; OUT.mkdir(exist_ok=True)
cases = load_cases()
sums = {json.loads(l)["key"]: json.loads(l) for l in (RUNS / "summaries.jsonl").read_text().splitlines()}
J = {}
for l in (RUNS / "judgments.jsonl").read_text().splitlines():
    j = json.loads(l); J[(j["judge"], j["skey"])] = j
items = []
for sk in sorted(sums):
    s = sums[sk]; a, b = J[("sonnet-5.5", sk)], J[("gpt-6.1-sol", sk)]
    st = cases[s["case"]]["levels"][s["level"]]["slot_status"]
    for sl, v in st.items():
        if v == "hole" and ((a["slots"][sl]["code"] == "ASSERTED") != (b["slots"][sl]["code"] == "ASSERTED")):
            items.append((sk, sl, a["slots"][sl]["code"], b["slots"][sl]["code"]))
print("disagreements:", len(items))
key, chunks = [], [[] for _ in range(5)]
for i, (sk, sl, ca, cb) in enumerate(items):
    s = sums[sk]; case = cases[s["case"]]
    cands = case["levels"][s["level"]].get("holes", {}).get(sl, {}).get("open_candidates", [])
    chunks[i % 5].append(f"##### ITEM {i} | slot {sl}\nQ: {case['slot_questions'][sl]}\nOPEN candidates: {'; '.join(cands)}\nSUMMARY:\n{s['summary']}\n")
    key.append({"i": i, "skey": sk, "slot": sl, "sonnet": ca, "gpt": cb})
for k, c in enumerate(chunks):
    (OUT / f"items_{k}.txt").write_text("\n".join(c))
(OUT / "key.json").write_text(json.dumps(key, indent=1))
print([len(c) for c in chunks])
