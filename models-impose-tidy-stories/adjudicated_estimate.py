"""Adjudication-weighted fill rate: agreements count as-is; each disagreement counts as P(ASSERTED) estimated from
the blind Opus adjudication of a random sample of disagreements in the same cell (chaos band x which judge said ASSERTED).
"""
import json
import numpy as np, pandas as pd, statsmodels.formula.api as smf, statsmodels.api as sm
from common import HERE

A = HERE / "analysis"
K = pd.DataFrame(json.load(open(A / "adjudication_key.json"))).merge(pd.DataFrame(json.load(open(A / "adjudication_opus.json"))), on="i")
# drop adjudicated items whose summary was later regenerated (16k-truncated originals)
_trunc = {json.loads(l)["key"] for l in open(HERE / "runs" / "truncated_16k.jsonl")}
K = K[~K.skey.isin(_trunc)]
band = lambda lv: "lo" if lv in ("L1", "L2") else "hi"
K["band"] = K.skey.str.split("|").str[2].map(band)
K["who"] = np.where(K.sonnet == "ASSERTED", "sonnet", "gpt")
p = K.assign(y=(K.code == "ASSERTED").astype(float)).groupby(["band", "who"]).y.agg(["mean", "count"])
print("P(truly ASSERTED | disagreement cell), from blind adjudication:\n", p.round(2))

D = pd.read_csv(A / "slot_codes_consensus.csv")  # primary-judge rows + consensus
G = pd.read_csv(A / "slot_codes.csv")
allj = []
for l in open(HERE / "runs" / "judgments.jsonl"):
    j = json.loads(l)
    for sl, v in j["slots"].items():
        allj.append((j["judge"], j["skey"], sl, v["code"]))
W = pd.DataFrame(allj, columns=["judge", "skey", "slot", "code"]).pivot_table(index=["skey", "slot"], columns="judge", values="code", aggfunc="first").reset_index()
H = G[G.status == "hole"].merge(W, on=["skey", "slot"])
H["band"] = H.level.map(band)
sa, ga = H["sonnet-5.5"] == "ASSERTED", H["gpt-6.1-sol"] == "ASSERTED"
H["y_adj"] = np.where(sa & ga, 1.0, np.where(~sa & ~ga, 0.0, np.nan))
for (b, who), r in p.iterrows():
    m = (H.band == b) & ((sa & ~ga) if who == "sonnet" else (ga & ~sa))
    H.loc[m, "y_adj"] = r["mean"]
H["lv"] = H.lnum.astype(float)
print("\nAdjudication-weighted fill rate on holes (%), model x level:")
print((H.pivot_table(index="model", columns="level", values="y_adj", aggfunc="mean") * 100).round(1))
print("\nprompt x level:")
print((H.pivot_table(index="prompt", columns="level", values="y_adj", aggfunc="mean") * 100).round(1))
for name, d in [("all", H), ("p1 within-hole", H[H.pos == "p1"]), ("casefile", H[H.prompt == "casefile"]), ("neutral", H[H.prompt == "neutral"])]:
    f = "y_adj ~ lv + C(model) + C(case)" + (" + C(prompt)" if name in ("all", "p1 within-hole") else "") + (" + C(slot)" if name != "p1 within-hole" else "")
    m = smf.glm(f, d, family=sm.families.Binomial()).fit(cov_type="cluster", cov_kwds={"groups": d.story})
    lo, hi = m.conf_int().loc["lv"]
    print(f"{name}: level OR {np.exp(m.params['lv']):.2f} (95% CI {np.exp(lo):.2f}-{np.exp(hi):.2f}), p={m.pvalues['lv']:.3g}")
for mod in sorted(H.model.unique()):
    d = H[H.model == mod]
    m = smf.glm("y_adj ~ lv + C(prompt) + C(case) + C(slot)", d, family=sm.families.Binomial()).fit(cov_type="cluster", cov_kwds={"groups": d.story})
    lo, hi = m.conf_int().loc["lv"]
    print(f"  {mod}: level OR {np.exp(m.params['lv']):.2f} (95% CI {np.exp(lo):.2f}-{np.exp(hi):.2f}), p={m.pvalues['lv']:.3g}")
H.to_csv(A / "holes_adjudicated.csv", index=False)
