"""Robustness of the per-model H1 result on majority-of-three codes: open models pooled, Gemini contrast."""
import numpy as np, pandas as pd, statsmodels.formula.api as smf, statsmodels.api as sm
from common import HERE
H = pd.read_csv(HERE / "analysis" / "holes_majority.csv")
H["open"] = (H.model != "gemini-4-argon").astype(int)
fit = lambda f, d: smf.glm(f, d, family=sm.families.Binomial()).fit(cov_type="cluster", cov_kwds={"groups": d.story})
def show(name, m, term="lv"):
    lo, hi = np.exp(m.conf_int().loc[term]); print(f"{name:40s} OR {np.exp(m.params[term]):.2f} ({lo:.2f}-{hi:.2f}) p={m.pvalues[term]:.3g}")
O = H[H.open == 1]
show("open models pooled", fit("y_mv ~ lv + C(model) + C(prompt) + C(case) + C(slot)", O))
show("open models, within-hole p1", fit("y_mv ~ lv + C(model) + C(prompt) + C(case)", O[O.pos == "p1"]))
show("open models, excluding culprit slot", fit("y_mv ~ lv + C(model) + C(prompt) + C(case) + C(slot)", O[O.slot != "culprit"]))
show("open models, casefile", fit("y_mv ~ lv + C(model) + C(case) + C(slot)", O[O.prompt == "casefile"]))
show("open models, neutral", fit("y_mv ~ lv + C(model) + C(case) + C(slot)", O[O.prompt == "neutral"]))
mi = fit("y_mv ~ lv * open + C(model) + C(prompt) + C(case) + C(slot)", H)
show("slope difference open vs Gemini (lv:open)", mi, "lv:open")
rng = np.random.default_rng(1); ors = []; cs = O.case.unique()
for _ in range(500):
    d = pd.concat([O[O.case == c].assign(case=f"{c}_{i}") for i, c in enumerate(rng.choice(cs, len(cs)))])
    try: ors.append(np.exp(smf.glm("y_mv ~ lv + C(model) + C(prompt) + C(case) + C(slot)", d, family=sm.families.Binomial()).fit().params["lv"]))
    except Exception: pass
ors = np.array(ors); print(f"open models case bootstrap: median {np.median(ors):.2f}, 95% CI {np.percentile(ors,2.5):.2f}-{np.percentile(ors,97.5):.2f}, P(OR<=1)={np.mean(ors<=1):.3f}")
for c in cs:
    show(f"  open models, drop {c}", fit("y_mv ~ lv + C(model) + C(prompt) + C(case) + C(slot)", O[O.case != c]))
# H2 contradictions with consensus + per model
CT = pd.read_csv(HERE / "analysis" / "slot_codes_consensus.csv"); CT = CT[CT.status == "contradiction"].copy(); CT["lv"] = CT.lnum.astype(float)
show("contradictions silently resolved (consensus), all", fit("consensus_tidy ~ lv + C(model) + C(prompt) + C(case) + C(slot)", CT))
show("contradictions, open models", fit("consensus_tidy ~ lv + C(model) + C(prompt) + C(case) + C(slot)", CT[CT.model != "gemini-4-argon"]))
