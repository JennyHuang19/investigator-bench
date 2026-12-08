"""Propagate adjudication-sample uncertainty: resample the 60 adjudicated items, recompute weights, refit H1."""
import json
import numpy as np, pandas as pd, statsmodels.formula.api as smf, statsmodels.api as sm
from common import HERE
A = HERE / "analysis"
H = pd.read_csv(A / "holes_adjudicated.csv")
K = pd.DataFrame(json.load(open(A / "adjudication_key.json"))).merge(pd.DataFrame(json.load(open(A / "adjudication_opus.json"))), on="i")
# drop adjudicated items whose summary was later regenerated (16k-truncated originals)
_trunc = {json.loads(l)["key"] for l in open(HERE / "runs" / "truncated_16k.jsonl")}
K = K[~K.skey.isin(_trunc)]
K["band"] = K.skey.str.split("|").str[2].map(lambda lv: "lo" if lv in ("L1", "L2") else "hi")
K["who"] = np.where(K.sonnet == "ASSERTED", "sonnet", "gpt"); K["y"] = (K.code == "ASSERTED").astype(float)
sa, ga = H["sonnet-5.5"] == "ASSERTED", H["gpt-6.1-sol"] == "ASSERTED"
cells = {(b, w): ((H.band == b) & ((sa & ~ga) if w == "sonnet" else (ga & ~sa))) for b in ("lo", "hi") for w in ("sonnet", "gpt")}
rng = np.random.default_rng(0); ors = []
for _ in range(300):
    # resample adjudicated items within each cell, and stories (case-level) for the data
    y = H.y_adj.copy()
    for (b, w), m in cells.items():
        k = K[(K.band == b) & (K.who == w)].y.values
        y[m] = rng.choice(k, len(k)).mean() if len(k) else np.nan
    d = H.assign(y_adj=y)
    cs = d.case.unique(); d = pd.concat([d[d.case == c].assign(case=f"{c}_{i}") for i, c in enumerate(rng.choice(cs, len(cs)))])
    try:
        m = smf.glm("y_adj ~ lv + C(model) + C(prompt) + C(case) + C(slot)", d, family=sm.families.Binomial()).fit()
        ors.append(np.exp(m.params["lv"]))
    except Exception:
        pass
ors = np.array(ors)
print(f"bootstrap (adjudication items + cases), n={len(ors)}: level OR median {np.median(ors):.2f}, 95% CI {np.percentile(ors,2.5):.2f}-{np.percentile(ors,97.5):.2f}, P(OR<=1)={np.mean(ors<=1):.3f}")
