"""Replicate trace-feature findings with the second trace coder (GPT-6.1 Terra, 25% subset)."""
import numpy as np, pandas as pd, statsmodels.formula.api as smf, statsmodels.api as sm
from analyze import kappa
from common import HERE
A = HERE / "analysis"
TT = pd.read_csv(A / "trace_level.csv"); T = pd.read_csv(A / "trace_slots.csv"); df = pd.read_csv(A / "slot_codes.csv")
both = set(TT[TT.judge == "gpt-6.1-terra"].skey)
W = TT[TT.skey.isin(both)].pivot_table(index="skey", columns="judge", values=["completeness_pressure", "fidelity_pressure", "self_flag_invent", "oscillation", "tension"], aggfunc="first")
print(f"subset: {len(both)} traces")
for v in ["completeness_pressure", "fidelity_pressure", "self_flag_invent", "oscillation"]:
    a, b = W[(v, "gpt-6.1-sol")].astype(bool), W[(v, "gpt-6.1-terra")].astype(bool)
    print(f"{v:22s} agree {np.mean(a == b):.0%}  kappa {kappa(a, b):.2f}  prev sol {a.mean():.0%} terra {b.mean():.0%}")
ws = T[T.skey.isin(both)].pivot_table(index=["skey", "slot"], columns="judge", values="noticed", aggfunc="first").dropna()
print(f"noticed (slot-level)  kappa {kappa(ws['gpt-6.1-sol'], ws['gpt-6.1-terra']):.2f}, n={len(ws)}")
ns = df[df.status != "stated"][["skey", "slot", "tidy", "lnum", "prompt", "model", "case"]]
for jd in ["gpt-6.1-sol", "gpt-6.1-terra"]:
    X = ns.merge(TT[(TT.judge == jd) & TT.skey.isin(both)][["skey", "completeness_pressure", "self_flag_invent", "fidelity_pressure"]], on="skey")
    X["lv"] = X.lnum.astype(float)
    for v in ["completeness_pressure", "self_flag_invent", "fidelity_pressure"]:
        X[v] = X[v].astype(int)
        m = smf.glm(f"tidy ~ {v} + lv + C(prompt) + C(model) + C(case) + C(slot)", X, family=sm.families.Binomial()).fit(cov_type="cluster", cov_kwds={"groups": X.skey})
        lo, hi = np.exp(m.conf_int().loc[v])
        print(f"  [{jd}] {v:22s} OR {np.exp(m.params[v]):.2f} ({lo:.2f}-{hi:.2f}) p={m.pvalues[v]:.3g}")
# knowing tidying with terra's 'noticed'
J = T[(T.judge == "gpt-6.1-terra")].merge(df[["skey", "slot", "tidy"]], on=["skey", "slot"])
J2 = T[(T.judge == "gpt-6.1-sol") & T.skey.isin(both)].merge(df[["skey", "slot", "tidy"]], on=["skey", "slot"])
for nm, d in [("terra", J), ("sol (same subset)", J2)]:
    k = d[d.noticed]
    print(f"knowing tidying [{nm}]: overall {k.tidy.mean():.0%} (n={len(k)}); by prompt", (k.groupby('prompt').tidy.mean()*100).round(0).to_dict())
