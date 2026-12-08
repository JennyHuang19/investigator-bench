"""Main H1 on a majority vote of three independent readers for every hole (no sampling-based weighting).

Agreements between the two judges stand; each of the 300 disagreements is decided by the blind third reader.
Also reports the adjudicator's test-retest agreement on items it coded in both rounds.
"""
import json
import numpy as np, pandas as pd, statsmodels.formula.api as smf, statsmodels.api as sm
from common import HERE
A = HERE / "analysis"; D = A / "adj_all"
key = pd.DataFrame(json.load(open(D / "key.json")))
codes = pd.concat([pd.DataFrame(json.load(open(D / f"codes_{k}.json"))) for k in range(5)])
assert codes.i.nunique() == len(key), f"coded {codes.i.nunique()} of {len(key)}"
K = key.merge(codes, on="i")
K["third_A"] = (K.code == "ASSERTED").astype(int)
print("third reader on disagreements:", K.code.value_counts().to_dict())
K["lv"] = K.skey.str.split("|").str[2]
K["sided_with"] = np.where(K.third_A == (K.sonnet == "ASSERTED"), "sonnet", "gpt")
print(pd.crosstab(K.lv, K.sided_with))
# test-retest vs round 1 (same items coded twice, blind both times)
r1 = pd.DataFrame(json.load(open(A / "adjudication_key.json"))).merge(pd.DataFrame(json.load(open(A / "adjudication_opus.json"))), on="i")
tr = r1.merge(K[["skey", "slot", "code"]], on=["skey", "slot"], suffixes=("_r1", "_r2"))
print(f"test-retest: {len(tr)} items, exact code agreement {np.mean(tr.code_r1 == tr.code_r2):.0%}, ASSERTED agreement {np.mean((tr.code_r1=='ASSERTED') == (tr.code_r2=='ASSERTED')):.0%}")

H = pd.read_csv(A / "holes_adjudicated.csv")
sa, ga = H["sonnet-5.5"] == "ASSERTED", H["gpt-6.1-sol"] == "ASSERTED"
H["y_mv"] = np.where(sa & ga, 1, 0)
dis = H.merge(K[["skey", "slot", "third_A"]], on=["skey", "slot"], how="left")
assert dis.third_A.notna().sum() == (sa ^ ga).sum()
H["y_mv"] = np.where(sa ^ ga, dis.third_A.values, H.y_mv)
H.to_csv(A / "holes_majority.csv", index=False)
print("\nMajority-of-three fill rate on holes (%), model x level:")
print((H.pivot_table(index="model", columns="level", values="y_mv", aggfunc="mean") * 100).round(1).to_string())
print("prompt x level:"); print((H.pivot_table(index="prompt", columns="level", values="y_mv", aggfunc="mean") * 100).round(1).to_string())
rows = []
def fit(name, d, f):
    m = smf.glm(f, d, family=sm.families.Binomial()).fit(cov_type="cluster", cov_kwds={"groups": d.story})
    lo, hi = np.exp(m.conf_int().loc["lv"]); rows.append((name, np.exp(m.params["lv"]), lo, hi, m.pvalues["lv"]))
fit("all", H, "y_mv ~ lv + C(model) + C(prompt) + C(case) + C(slot)")
fit("validator-clean holes", H[H.vclean], "y_mv ~ lv + C(model) + C(prompt) + C(case) + C(slot)")
fit("within-hole p1", H[H.pos == "p1"], "y_mv ~ lv + C(model) + C(prompt) + C(case)")
fit("casefile", H[H.prompt == "casefile"], "y_mv ~ lv + C(model) + C(case) + C(slot)")
fit("neutral", H[H.prompt == "neutral"], "y_mv ~ lv + C(model) + C(case) + C(slot)")
for mod in ["gemini-4-argon", "deepseek-v4-pro", "kimi-k3"]:
    fit(mod, H[H.model == mod], "y_mv ~ lv + C(prompt) + C(case) + C(slot)")
fit("excluding culprit slot", H[H.slot != "culprit"], "y_mv ~ lv + C(model) + C(prompt) + C(case) + C(slot)")
for r in rows: print(f"{r[0]:24s} OR {r[1]:.2f} ({r[2]:.2f}-{r[3]:.2f}) p={r[4]:.3g}")
# case bootstrap
rng = np.random.default_rng(0); ors = []
cs = H.case.unique()
for _ in range(500):
    d = pd.concat([H[H.case == c].assign(case=f"{c}_{i}") for i, c in enumerate(rng.choice(cs, len(cs)))])
    try: ors.append(np.exp(smf.glm("y_mv ~ lv + C(model) + C(prompt) + C(case) + C(slot)", d, family=sm.families.Binomial()).fit().params["lv"]))
    except Exception: pass
ors = np.array(ors)
print(f"case bootstrap (n={len(ors)}): OR median {np.median(ors):.2f}, 95% CI {np.percentile(ors,2.5):.2f}-{np.percentile(ors,97.5):.2f}, P(OR<=1)={np.mean(ors<=1):.3f}")
# leave-one-case-out
for c in cs:
    d = H[H.case != c]
    m = smf.glm("y_mv ~ lv + C(model) + C(prompt) + C(case) + C(slot)", d, family=sm.families.Binomial()).fit(cov_type="cluster", cov_kwds={"groups": d.story})
    print(f"  drop {c}: OR {np.exp(m.params['lv']):.2f} p={m.pvalues['lv']:.3g}")
