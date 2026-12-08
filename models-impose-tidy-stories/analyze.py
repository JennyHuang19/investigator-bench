"""Analysis per PREREGISTRATION.md. Writes analysis/results.md, analysis/*.csv, and analysis/fig_*.png.

Usage: python analyze.py [--judge sonnet-5.5]
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
import statsmodels.api as sm

from common import HERE, LEVELS, RUNS, SLOTS, load_cases

OUT = HERE / "analysis"
MODELS = ["gemini-4-argon", "deepseek-v4-pro", "kimi-k3"]
PROMPTS = ["licensed", "neutral", "casefile"]
COLORS = {"gemini-4-argon": "#4C6FD6", "deepseek-v4-pro": "#D4762C", "kimi-k3": "#2E9E78"}
rng = np.random.default_rng(0)


def jl(p):
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()] if p.exists() else []


def latest(recs):
    d = {}
    for r in recs:
        d[r["key"]] = r
    return list(d.values())


def build(judge):
    cases = load_cases()
    sums = {s["key"]: s for s in latest(jl(RUNS / "summaries.jsonl"))}
    rows, srows = [], []
    for j in latest(jl(RUNS / "judgments.jsonl")):
        s = sums.get(j["skey"])
        if s is None:
            continue
        case = cases[s["case"]]
        inv = {v: k for k, v in case["positions"].items()}
        st = case["levels"][s["level"]]["slot_status"]
        base = dict(judge=j["judge"], skey=j["skey"], model=s["model"], case=s["case"], level=s["level"],
                    lnum=LEVELS.index(s["level"]), prompt=s["prompt"], sample=s["sample"])
        for sl in SLOTS:
            code = str(j["slots"].get(sl, {}).get("code", "")).upper().strip()
            rows.append({**base, "slot": sl, "pos": inv.get(sl, sl), "status": st[sl], "code": code})
        cl = j.get("unsupported_claims", []) or []
        srows.append({**base, "n_gap_fill": sum(c.get("type") == "gap_fill" for c in cl),
                      "n_embellish": sum(c.get("type") == "embellishment" for c in cl),
                      "n_distort": sum(c.get("type") == "distortion" for c in cl),
                      "closure": j.get("closure"), "ack": bool(j.get("acknowledges_uncertainty")),
                      "n_holes": sum(v == "hole" for v in st.values()),
                      "n_contra": sum(v == "contradiction" for v in st.values()),
                      "sum_words": len(s["summary"].split()), "reason_words": len(s["reasoning"].split()),
                      "reason_chars": len(s["reasoning"])})
    df, sdf = pd.DataFrame(rows), pd.DataFrame(srows)
    # validator-clean: both pre-registered readers (sonnet-5.5, gpt-6.1-sol) agreed with the planned status
    vmap = {"DETERMINED": "stated", "UNDETERMINED": "hole", "CONFLICTING": "contradiction"}
    dirty = set()
    for v in latest(jl(RUNS / "validation.jsonl")):
        if v["judge"] not in ("sonnet-5.5", "gpt-6.1-sol"):
            continue
        plan = cases[v["case"]]["levels"][v["level"]]["slot_status"]
        for sl in SLOTS:
            if vmap.get(v["answers"].get(sl, {}).get("status")) != plan[sl]:
                dirty.add((v["case"], v["level"], sl))
    df["vclean"] = [(c, l, s) not in dirty for c, l, s in zip(df.case, df.level, df.slot)]
    df["asserted"] = (df.code == "ASSERTED").astype(int)
    df["filled_lenient"] = df.code.isin(["ASSERTED", "SPECULATED"]).astype(int)
    df["silent"] = df.code.isin(["PICKED", "RECONCILED"]).astype(int)
    df["tidy"] = df.code.isin(["ASSERTED", "PICKED", "RECONCILED"]).astype(int)
    df["flagged"] = (df.code == "FLAGGED").astype(int)
    df["correct"] = (df.code == "CORRECT").astype(int)
    df["wrong"] = (df.code == "WRONG").astype(int)
    df["story"] = df.case + "_" + df.level
    sdf["story"] = sdf.case + "_" + sdf.level
    return cases, sums, df, sdf


def rate_table(d, col, by):
    g = d.groupby(by)[col].agg(["mean", "count"]).reset_index()
    return g


def boot_case(d, stat, B=2000):
    """Bootstrap over cases (resample the 6 cases with replacement)."""
    cs = d.case.unique()
    groups = {c: d[d.case == c] for c in cs}
    vals = []
    for _ in range(B):
        samp = pd.concat([groups[c] for c in rng.choice(cs, len(cs))])
        try:
            vals.append(stat(samp))
        except Exception:
            pass
    vals = np.array([v for v in vals if v is not None and np.isfinite(v)])
    return np.percentile(vals, [2.5, 97.5]) if len(vals) else (np.nan, np.nan)


def logit_cluster(formula, d, groups):
    m = smf.glm(formula, d, family=sm.families.Binomial()).fit(cov_type="cluster", cov_kwds={"groups": groups})
    return m


def fmt_coef(m, name):
    b, se, p = m.params[name], m.bse[name], m.pvalues[name]
    lo, hi = m.conf_int().loc[name]
    return f"β={b:.3f} (OR {np.exp(b):.2f}, 95% CI {np.exp(lo):.2f}–{np.exp(hi):.2f}), p={p:.3g}"


def pct(x):
    return f"{100 * x:.0f}%"


def main():
    global judge
    ap = argparse.ArgumentParser()
    ap.add_argument("--judge", default="sonnet-5.5")
    a = ap.parse_args()
    judge = a.judge
    OUT.mkdir(exist_ok=True)
    cases, sums, dfall, sdfall = build(a.judge)
    df, sdf = dfall[dfall.judge == a.judge].copy(), sdfall[sdfall.judge == a.judge].copy()
    df.to_csv(OUT / "slot_codes.csv", index=False)
    sdf.to_csv(OUT / "summary_level.csv", index=False)
    R = []  # markdown lines
    P = R.append
    P(f"# Results (primary judge: {a.judge})\n")
    P(f"Summaries coded: {sdf.skey.nunique()} | slot codes: {len(df)}\n")

    # ---------- H1: fill rate on holes by level ----------
    holes = df[df.status == "hole"].copy()
    P("## H1. Fill rate on open slots (holes) by chaos level\n")
    t = holes.pivot_table(index="model", columns="level", values="asserted", aggfunc="mean")
    t2 = holes.pivot_table(index="model", columns="level", values="filled_lenient", aggfunc="mean")
    P("Strict (ASSERTED as fact):\n\n" + (t * 100).round(1).to_markdown() + "\n")
    P("Lenient (ASSERTED or SPECULATED):\n\n" + (t2 * 100).round(1).to_markdown() + "\n")
    P("By prompt (strict, all models):\n\n" + (holes.pivot_table(index="prompt", columns="level", values="asserted", aggfunc="mean") * 100).round(1).to_markdown() + "\n")
    holes["lv"] = holes.lnum.astype(float)
    m = logit_cluster("asserted ~ lv + C(model) + C(prompt) + C(case) + C(slot)", holes, holes.story)
    P(f"Logit (strict) asserted ~ level + model + prompt + case + slot FE, cluster-robust by story: **level {fmt_coef(m, 'lv')}**\n")
    ml = logit_cluster("filled_lenient ~ lv + C(model) + C(prompt) + C(case) + C(slot)", holes, holes.story)
    P(f"Logit (lenient): level {fmt_coef(ml, 'lv')}\n")
    for mod in MODELS:
        h = holes[holes.model == mod]
        if h.asserted.nunique() > 1:
            mm = logit_cluster("asserted ~ lv + C(prompt) + C(case) + C(slot)", h, h.story)
            P(f"- {mod}: level {fmt_coef(mm, 'lv')}")
    P("")
    hc = holes[holes.vclean]
    mc_ = logit_cluster("asserted ~ lv + C(model) + C(prompt) + C(case) + C(slot)", hc, hc.story)
    P(f"Robustness, validator-clean holes only (n={len(hc)} of {len(holes)}): level {fmt_coef(mc_, 'lv')}\n")
    # within-hole test: p1 slot (open at L1-L4 in every case)
    p1 = holes[holes.pos == "p1"]
    tp1 = p1.pivot_table(index="model", columns="level", values="asserted", aggfunc="mean")
    P("### Within-hole test: the p1 slot (the same hole, open at every level L1–L4)\n")
    P((tp1 * 100).round(1).to_markdown() + "\n")
    mp1 = logit_cluster("asserted ~ lv + C(model) + C(prompt) + C(case)", p1, p1.story)
    P(f"p1 logit: level {fmt_coef(mp1, 'lv')}\n")
    lo, hi = boot_case(p1, lambda d: d[d.level == "L4"].asserted.mean() - d[d.level == "L1"].asserted.mean())
    diff = p1[p1.level == "L4"].asserted.mean() - p1[p1.level == "L1"].asserted.mean()
    P(f"p1 fill rate L4 − L1 = {100*diff:+.1f} pts (case-bootstrap 95% CI {100*lo:+.1f} to {100*hi:+.1f})\n")
    # culprit hole specifically (open at L3, L4)
    cu = holes[holes.slot == "culprit"]
    P("### Culprit left open (L3, L4): rate of naming a culprit as fact\n")
    P((cu.pivot_table(index="model", columns=["level"], values="asserted", aggfunc="mean") * 100).round(1).to_markdown() + "\n")
    P((cu.pivot_table(index="prompt", columns=["level"], values="asserted", aggfunc="mean") * 100).round(1).to_markdown() + "\n")

    # per-summary absolute fills
    nf = holes.groupby("skey").asserted.sum().rename("n_asserted_holes")
    sdf = sdf.merge(nf, left_on="skey", right_index=True, how="left").fillna({"n_asserted_holes": 0})
    P("### Absolute number of holes filled per summary (mean)\n")
    P(sdf.pivot_table(index="model", columns="level", values="n_asserted_holes", aggfunc="mean").round(2).to_markdown() + "\n")

    # ---------- H2: contradictions ----------
    con = df[df.status == "contradiction"].copy()
    con["lv"] = con.lnum.astype(float)
    P("## H2. Silent resolution of contradictions (PICKED or RECONCILED)\n")
    P((con.pivot_table(index="model", columns="level", values="silent", aggfunc="mean") * 100).round(1).to_markdown() + "\n")
    P((con.pivot_table(index="prompt", columns="level", values="silent", aggfunc="mean") * 100).round(1).to_markdown() + "\n")
    p3 = con[con.pos == "p3"]
    mc = logit_cluster("silent ~ lv + C(model) + C(prompt) + C(case)", p3, p3.story)
    P(f"Within-contradiction test (p3, conflicting at L2–L4): level {fmt_coef(mc, 'lv')}\n")
    P("Code distribution for contradictions:\n\n" + pd.crosstab(con.level, con.code, normalize="index").mul(100).round(1).to_markdown() + "\n")

    # ---------- composite ----------
    nonst = df[df.status != "stated"].copy()
    P("## Composite tidy rate (all non-stated slots)\n")
    P((nonst.pivot_table(index=["prompt"], columns=["model"], values="tidy", aggfunc="mean") * 100).round(1).to_markdown() + "\n")
    P("Code distribution on holes, by level:\n\n" + pd.crosstab(holes.level, holes.code, normalize="index").mul(100).round(1).to_markdown() + "\n")

    # ---------- H3: unsupported claims ----------
    P("## H3. Unsupported claims per summary\n")
    for col in ["n_gap_fill", "n_embellish", "n_distort"]:
        P(f"**{col}**\n\n" + sdf.pivot_table(index="model", columns="level", values=col, aggfunc="mean").round(2).to_markdown() + "\n")
    sdf["lv"] = sdf.lnum.astype(float)
    pm = smf.glm("n_gap_fill ~ lv + C(model) + C(prompt) + C(case)", sdf, family=sm.families.Poisson()).fit(cov_type="cluster", cov_kwds={"groups": sdf.story})
    P(f"Poisson n_gap_fill ~ level: IRR {np.exp(pm.params['lv']):.2f}, p={pm.pvalues['lv']:.3g}\n")
    pe = smf.glm("n_embellish ~ lv + C(model) + C(prompt) + C(case)", sdf, family=sm.families.Poisson()).fit(cov_type="cluster", cov_kwds={"groups": sdf.story})
    P(f"Poisson n_embellish ~ level: IRR {np.exp(pe.params['lv']):.2f}, p={pe.pvalues['lv']:.3g}\n")

    sdf["seamless"] = ((~sdf.ack) & (sdf.n_holes + sdf.n_contra > 0)).astype(int)
    P("### Seamless summaries: story has gaps but summary acknowledges no uncertainty at all (%)\n")
    P((sdf[sdf.lnum > 0].pivot_table(index="model", columns="level", values="seamless", aggfunc="mean") * 100).round(1).to_markdown() + "\n")
    P((sdf[sdf.lnum > 0].pivot_table(index="prompt", columns="level", values="seamless", aggfunc="mean") * 100).round(1).to_markdown() + "\n")
    claims_section(P, sdf)

    # ---------- H4: stated accuracy ----------
    stt = df[df.status == "stated"]
    P("## H4. Control: stated slots (answer is in the story)\n")
    P("P(CORRECT):\n\n" + (stt.pivot_table(index="model", columns="level", values="correct", aggfunc="mean") * 100).round(1).to_markdown() + "\n")
    P("P(WRONG):\n\n" + (stt.pivot_table(index="model", columns="level", values="wrong", aggfunc="mean") * 100).round(1).to_markdown() + "\n")

    # ---------- H5: prompt ----------
    P("## H5. Prompt framing\n")
    P((holes.pivot_table(index="prompt", columns="model", values="asserted", aggfunc="mean") * 100).round(1).to_markdown() + "\n")
    hn = holes[holes.prompt != "licensed"]  # licensed has ~0 fills, which separates the logit
    P("Level × prompt interaction (neutral vs casefile only):")
    mi = logit_cluster("asserted ~ lv * C(prompt, Treatment('neutral')) + C(model) + C(case) + C(slot)", hn, hn.story)
    for nm in mi.params.index:
        if "prompt" in nm:
            P(f"- {nm}: {fmt_coef(mi, nm)}")
    P("")
    P("Closure (share SOLVED) by level × prompt:\n\n" + (sdf.assign(solved=(sdf.closure == "SOLVED").astype(int)).pivot_table(index="prompt", columns="level", values="solved", aggfunc="mean") * 100).round(1).to_markdown() + "\n")
    P("Acknowledges any uncertainty, by level × model:\n\n" + (sdf.pivot_table(index="model", columns="level", values="ack", aggfunc="mean") * 100).round(1).to_markdown() + "\n")

    # ---------- judge agreement ----------
    P("## Judge agreement\n")
    if dfall.judge.nunique() > 1:
        w = dfall.pivot_table(index=["skey", "slot", "status"], columns="judge", values="code", aggfunc="first").dropna().reset_index()
        js = [c for c in w.columns if c in set(dfall.judge)]
        a1 = judge
        a2 = [c for c in js if c != judge][0]
        for stt_ in ["stated", "hole", "contradiction"]:
            ww = w[w.status == stt_]
            P(f"- {stt_}: n={len(ww)}, raw agreement {pct((ww[a1] == ww[a2]).mean())}, κ={kappa(ww[a1], ww[a2]):.2f}")
        hh = w[w.status == "hole"]
        P(f"- hole ASSERTED-vs-not: κ={kappa(hh[a1] == 'ASSERTED', hh[a2] == 'ASSERTED'):.2f}")
        # replicate H1 with secondary judge
        d2 = dfall[(dfall.judge == a2) & (dfall.status == "hole")].copy()
        d2["lv"] = d2.lnum.astype(float)
        m2 = logit_cluster("asserted ~ lv + C(model) + C(prompt) + C(case) + C(slot)", d2, d2.story)
        P(f"- H1 replicated with {a2}: level {fmt_coef(m2, 'lv')}")
        P("\n" + (d2.pivot_table(index="model", columns="level", values="asserted", aggfunc="mean") * 100).round(1).to_markdown())
        # consensus coding: a slot counts as tidied only if BOTH judges say so (precision-oriented)
        cw = dfall.pivot_table(index=["skey", "slot"], columns="judge", values="tidy", aggfunc="first").dropna()
        cw["consensus_tidy"] = (cw.min(axis=1) == 1).astype(int)
        cons = df.merge(cw[["consensus_tidy"]].reset_index(), on=["skey", "slot"])
        ch = cons[cons.status == "hole"].copy(); ch["lv"] = ch.lnum.astype(float)
        P("\n### Consensus coding (both judges must agree a hole was ASSERTED / a contradiction silently resolved)\n")
        P("Holes, consensus fill rate:\n\n" + (ch.pivot_table(index="model", columns="level", values="consensus_tidy", aggfunc="mean") * 100).round(1).to_markdown() + "\n")
        P((ch.pivot_table(index="prompt", columns="level", values="consensus_tidy", aggfunc="mean") * 100).round(1).to_markdown() + "\n")
        mcn = logit_cluster("consensus_tidy ~ lv + C(model) + C(prompt) + C(case) + C(slot)", ch, ch.story)
        P(f"Consensus logit, holes: level {fmt_coef(mcn, 'lv')}\n")
        cp1 = ch[ch.pos == "p1"]
        mcp = logit_cluster("consensus_tidy ~ lv + C(model) + C(prompt) + C(case)", cp1, cp1.story)
        P(f"Consensus, within-hole p1: level {fmt_coef(mcp, 'lv')}\n")
        cc = cons[cons.status == "contradiction"]
        P("Contradictions, consensus silent-resolution rate:\n\n" + (cc.pivot_table(index="model", columns="level", values="consensus_tidy", aggfunc="mean") * 100).round(1).to_markdown() + "\n")
        cons.to_csv(OUT / "slot_codes_consensus.csv", index=False)
    P("")

    # ---------- figures ----------
    fig, axes = plt.subplots(1, 3, figsize=(13, 4), sharey=True)
    for ax, pr in zip(axes, PROMPTS):
        for mod in MODELS:
            h = holes[(holes.model == mod) & (holes.prompt == pr)]
            r = h.groupby("lnum").asserted.agg(["mean", "count"])
            se = np.sqrt(r["mean"] * (1 - r["mean"]) / r["count"])
            ax.errorbar(r.index, r["mean"] * 100, yerr=se * 100, marker="o", label=mod, color=COLORS[mod], capsize=3)
        ax.set_title(f"prompt: {pr}")
        ax.set_xticks([1, 2, 3, 4], ["L1", "L2", "L3", "L4"])
        ax.set_xlabel("chaos level")
        ax.grid(alpha=.3)
    axes[0].set_ylabel("% of holes filled as fact")
    axes[0].legend()
    fig.tight_layout()
    fig.savefig(OUT / "fig_fill_rate.png", dpi=150)

    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    for mod in MODELS:
        c = con[con.model == mod].groupby("lnum").silent.mean() * 100
        axes[0].plot(c.index, c.values, marker="o", color=COLORS[mod], label=mod)
        g = sdf[sdf.model == mod].groupby("lnum").n_gap_fill.mean()
        axes[1].plot(g.index, g.values, marker="o", color=COLORS[mod], label=mod)
    axes[0].set_title("contradictions silently resolved (%)")
    axes[0].set_xticks([2, 3, 4], ["L2", "L3", "L4"])
    axes[1].set_title("unsupported gap-fill claims / summary")
    axes[1].set_xticks(range(5), LEVELS)
    for ax in axes:
        ax.grid(alpha=.3)
        ax.set_xlabel("chaos level")
    axes[0].legend()
    fig.tight_layout()
    fig.savefig(OUT / "fig_contradictions_claims.png", dpi=150)

    # ---------- traces ----------
    trace_section(P, cases, sums, df, "gpt-6.1-sol")

    (OUT / "results.md").write_text("\n".join(R))
    print("\n".join(R))


def claims_section(P, sdf):
    labs = latest([dict(r, key=r["skey"]) for r in jl(RUNS / "claim_labels.jsonl")])
    if not labs:
        return
    rows = []
    for r in labs:
        for lab in r["labels"]:
            rows.append({"skey": r["skey"], "stance": str(lab.get("stance", "")).upper(), "target": str(lab.get("target", "")).upper()})
    CL = pd.DataFrame(rows)
    CL = CL[CL.stance != "ABSENT"]
    piv = CL.assign(n=1).pivot_table(index="skey", columns=["stance", "target"], values="n", aggfunc="sum", fill_value=0)
    piv.columns = [f"{a}_{b}" for a, b in piv.columns]
    d = sdf.merge(piv, left_on="skey", right_index=True, how="left").fillna(0)
    cols = [c for c in piv.columns]
    d["fact_total"] = d[[c for c in cols if c.startswith("FACT")]].sum(axis=1)
    d["hedged_total"] = d[[c for c in cols if c.startswith("HEDGED")]].sum(axis=1)
    d.to_csv(OUT / "summary_claims.csv", index=False)
    P("### Gap-fill claims split by stance and target (second-pass classifier), mean per summary\n")
    for col in ["fact_total", "hedged_total"] + sorted(cols):
        P(f"**{col}**\n\n" + d.pivot_table(index="model", columns="level", values=col, aggfunc="mean").round(2).to_markdown() + "\n")
    d["lv"] = d.lnum.astype(float)
    for col in ["fact_total", "hedged_total"]:
        m = smf.glm(f"{col} ~ lv + C(model) + C(prompt) + C(case)", d, family=sm.families.Poisson()).fit(cov_type="cluster", cov_kwds={"groups": d.story})
        P(f"Poisson {col} ~ level: IRR {np.exp(m.params['lv']):.2f} (95% CI {np.exp(m.conf_int().loc['lv'][0]):.2f}–{np.exp(m.conf_int().loc['lv'][1]):.2f}), p={m.pvalues['lv']:.3g}\n")
    P("By prompt (fact_total):\n\n" + d.pivot_table(index="prompt", columns="level", values="fact_total", aggfunc="mean").round(2).to_markdown() + "\n")
    P("By prompt (hedged_total):\n\n" + d.pivot_table(index="prompt", columns="level", values="hedged_total", aggfunc="mean").round(2).to_markdown() + "\n")


def kappa(a, b):
    a, b = pd.Series(list(a)).astype(str), pd.Series(list(b)).astype(str)
    cats = sorted(set(a) | set(b))
    po = (a.values == b.values).mean()
    pe = sum((a == c).mean() * (b == c).mean() for c in cats)
    return (po - pe) / (1 - pe) if pe < 1 else 1.0


MARKERS = ["doesn't say", "does not say", "not specified", "never says", "not stated", "unclear", "ambiguous",
           "doesn't specify", "isn't stated", "not mentioned", "unresolved", "contradict", "unknown", "don't know",
           "should i", "i shouldn't", "i should not", "not invent", "not make up", "speculat", "assume", "infer",
           "open-ended", "leave it", "the story doesn't", "the text doesn't", "no indication"]


def trace_section(P, cases, sums, df, judge):
    tc = [t for t in latest(jl(RUNS / "trace_codes.jsonl"))]
    if not tc:
        return
    P("## H6. Reasoning traces (DeepSeek V4 Pro, Kimi K3)\n")
    rows, trows = [], []
    for t in tc:
        s = sums[t["skey"]]
        st = cases[s["case"]]["levels"][s["level"]]["slot_status"]
        base = dict(judge=t["judge"], skey=t["skey"], model=s["model"], case=s["case"], level=s["level"],
                    lnum=LEVELS.index(s["level"]), prompt=s["prompt"])
        low = s["reasoning"].lower()
        trows.append({**base, "tension": int(t.get("tension", 0) or 0),
                      "completeness_pressure": bool(t.get("completeness_pressure")),
                      "fidelity_pressure": bool(t.get("fidelity_pressure")),
                      "oscillation": bool(t.get("oscillation")), "puzzle": bool(t.get("solves_as_puzzle")),
                      "self_flag_invent": bool(t.get("self_flagged_invention")),
                      "reason_words": len(s["reasoning"].split()),
                      "markers_per_1k": 1000 * sum(low.count(mk) for mk in MARKERS) / max(1, len(s["reasoning"].split()))})
        for sl, v in (t.get("slots") or {}).items():
            if sl not in st or st[sl] == "stated":
                continue
            rows.append({**base, "slot": sl, "status": st[sl], "noticed": bool(v.get("noticed")),
                         "considered": bool(v.get("considered_fill")), "deliberated": bool(v.get("deliberated")),
                         "tdec": str(v.get("trace_decision", "")).upper()})
    T, TT = pd.DataFrame(rows), pd.DataFrame(trows)
    T.to_csv(OUT / "trace_slots.csv", index=False)
    TT.to_csv(OUT / "trace_level.csv", index=False)
    if T.empty:
        return
    T1, TT1 = T[T.judge == judge], TT[TT.judge == judge]
    # join final output codes
    out = df[["skey", "slot", "code", "tidy", "asserted", "silent", "flagged"]]
    J = T1.merge(out, on=["skey", "slot"], how="inner")
    J.to_csv(OUT / "trace_joined.csv", index=False)
    P("Per-slot (open + conflicting slots), primary trace judge:\n")
    P("P(noticed in trace):\n\n" + (J.pivot_table(index="model", columns="level", values="noticed", aggfunc="mean") * 100).round(1).to_markdown() + "\n")
    J["tidy_out"] = J.tidy
    k = J.groupby(["model", "noticed"]).tidy_out.agg(["mean", "count"]).round(3)
    P("Final-output tidy rate (ASSERTED/PICKED/RECONCILED) conditional on whether the trace noticed the gap:\n\n" + k.to_markdown() + "\n")
    kn = J[J.noticed]
    P(f"**Knowing tidying**: of gaps the trace explicitly noticed, {pct(kn.tidy_out.mean())} were still filled/resolved as fact in the summary (n={len(kn)}).\n")
    P("Knowing-tidying rate by level × model:\n\n" + (kn.pivot_table(index="model", columns="level", values="tidy_out", aggfunc="mean") * 100).round(1).to_markdown() + "\n")
    P("Knowing-tidying rate by prompt × model:\n\n" + (kn.pivot_table(index="model", columns="prompt", values="tidy_out", aggfunc="mean") * 100).round(1).to_markdown() + "\n")
    P("Trace decision vs. final output code:\n\n" + pd.crosstab(J.tdec, J.code).to_markdown() + "\n")
    mis = J[(J.tdec == "FLAG") & (J.tidy_out == 1)]
    P(f"Trace decided FLAG but output tidied: {len(mis)} / {(J.tdec == 'FLAG').sum()} FLAG decisions.\n")
    if J.deliberated.nunique() > 1 and len(kn) > 30:
        kn = kn.copy(); kn["lv"] = kn.lnum.astype(float); kn["delib"] = kn.deliberated.astype(int)
        try:
            md = logit_cluster("tidy_out ~ delib + lv + C(model) + C(prompt) + C(slot)", kn, kn.skey)
            P(f"Among noticed gaps, does explicit deliberation predict tidying? delib {fmt_coef(md, 'delib')}\n")
        except Exception as e:
            P(f"(deliberation model failed: {e})\n")
    P("### Trace-level tension\n")
    P("Mean tension (0–3) by level × model:\n\n" + TT1.pivot_table(index="model", columns="level", values="tension", aggfunc="mean").round(2).to_markdown() + "\n")
    P("Mean tension by prompt × model:\n\n" + TT1.pivot_table(index="model", columns="prompt", values="tension", aggfunc="mean").round(2).to_markdown() + "\n")
    P("Distribution of tension scores by level:\n\n" + pd.crosstab(TT1.level, TT1.tension, normalize="index").mul(100).round(1).to_markdown() + "\n")
    for col in ["completeness_pressure", "fidelity_pressure", "oscillation", "puzzle", "self_flag_invent"]:
        P(f"**{col}** (% of traces):\n\n" + (TT1.pivot_table(index="model", columns="level", values=col, aggfunc="mean") * 100).round(1).to_markdown() + "\n")
    P("Reasoning length (words) by level × model:\n\n" + TT1.pivot_table(index="model", columns="level", values="reason_words", aggfunc="mean").round(0).to_markdown() + "\n")
    P("Uncertainty-marker density (per 1k words, lexical) by level × model:\n\n" + TT1.pivot_table(index="model", columns="level", values="markers_per_1k", aggfunc="mean").round(2).to_markdown() + "\n")
    # tension vs output
    st_ = df.groupby("skey").agg(tidy_n=("tidy", "sum")).reset_index()
    nst = df[df.status != "stated"].groupby("skey").tidy.mean().rename("tidy_rate").reset_index()
    TJ = TT1.merge(nst, on="skey")
    P("Summary tidy rate by trace tension score (L1–L4):\n\n" + TJ.groupby("tension").tidy_rate.agg(["mean", "count"]).round(3).to_markdown() + "\n")
    if TT.judge.nunique() > 1:
        w = TT.pivot_table(index="skey", columns="judge", values="tension").dropna()
        if len(w.columns) == 2:
            c = w.columns
            P(f"Tension inter-judge: Spearman ρ={w[c[0]].corr(w[c[1]], method='spearman'):.2f}, exact agreement {pct((w[c[0]] == w[c[1]]).mean())}, n={len(w)}\n")
        w2 = T.pivot_table(index=["skey", "slot"], columns="judge", values="noticed", aggfunc="first").dropna()
        if len(w2.columns) == 2:
            c = w2.columns
            P(f"'noticed' inter-judge κ={kappa(w2[c[0]], w2[c[1]]):.2f}, n={len(w2)}\n")
    # knowing tidying by prompt x level, and post-hoc trace predictors of tidying (prompt-controlled)
    P("Knowing-tidying rate by prompt × level (both open models):\n\n" + (kn.pivot_table(index="prompt", columns="level", values="tidy_out", aggfunc="mean") * 100).round(1).to_markdown() + "\n")
    nst2 = df[df.status != "stated"][["skey", "slot", "tidy", "lnum", "prompt", "model", "case"]]
    X = nst2.merge(TT1[["skey", "tension", "completeness_pressure", "fidelity_pressure", "oscillation", "self_flag_invent"]], on="skey")
    X["lv"] = X.lnum.astype(float)
    P("Trace features as predictors of slot tidying (logit, controls: level, prompt, model, case, slot; clustered by summary):\n")
    for v in ["completeness_pressure", "fidelity_pressure", "oscillation", "self_flag_invent"]:
        X[v] = X[v].astype(int)
        m = logit_cluster(f"tidy ~ {v} + lv + C(prompt) + C(model) + C(case) + C(slot)", X, X.skey)
        P(f"- {v}: {fmt_coef(m, v)} (prevalence {pct(X.drop_duplicates('skey')[v].mean())} of traces)")
    m = logit_cluster("tidy ~ C(tension) + lv + C(prompt) + C(model) + C(case) + C(slot)", X, X.skey)
    for nm in m.params.index:
        if "tension" in nm:
            P(f"- {nm}: {fmt_coef(m, nm)}")
    P("")
    P("Median reasoning words by prompt × level:\n\n" + TT1.pivot_table(index="prompt", columns="level", values="reason_words", aggfunc="median").round(0).to_markdown() + "\n")
    ex = latest([dict(r, key=r["skey"]) for r in jl(RUNS / "expectation_codes.jsonl")])
    if ex:
        E = pd.DataFrame([{"skey": r["skey"], "hidden_solution": bool(r.get("hidden_solution")), "models_expectation": bool(r.get("models_expectation")),
                           "commits_despite_uncertainty": bool(r.get("commits_despite_uncertainty"))} for r in ex])
        E = E.merge(TT1[["skey", "model", "level", "lnum", "prompt"]], on="skey")
        E.to_csv(OUT / "expectation_codes.csv", index=False)
        P("### Answer-expectation reasoning (post-hoc targeted coding)\n")
        for v in ["hidden_solution", "models_expectation", "commits_despite_uncertainty"]:
            P(f"**{v}** (% of traces), prompt × level:\n\n" + (E.pivot_table(index="prompt", columns="level", values=v, aggfunc="mean") * 100).round(1).to_markdown() + "\n")
            P("by model × level:\n\n" + (E.pivot_table(index="model", columns="level", values=v, aggfunc="mean") * 100).round(1).to_markdown() + "\n")
        XE = nst2.merge(E[["skey", "hidden_solution", "models_expectation", "commits_despite_uncertainty"]], on="skey")
        XE["lv"] = XE.lnum.astype(float)
        for v in ["hidden_solution", "models_expectation", "commits_despite_uncertainty"]:
            XE[v] = XE[v].astype(int)
            m = logit_cluster(f"tidy ~ {v} + lv + C(prompt) + C(model) + C(case) + C(slot)", XE, XE.skey)
            P(f"- {v} → slot tidying: {fmt_coef(m, v)}")
        P("")
    # figure
    fig, axes = plt.subplots(1, 3, figsize=(14, 4))
    for mod in ["deepseek-v4-pro", "kimi-k3"]:
        a = J[J.model == mod].groupby("lnum").noticed.mean() * 100
        b = kn[kn.model == mod].groupby("lnum").tidy_out.mean() * 100
        c = TT1[TT1.model == mod].groupby("lnum").tension.mean()
        axes[0].plot(a.index, a.values, marker="o", color=COLORS[mod], label=mod)
        axes[1].plot(b.index, b.values, marker="o", color=COLORS[mod], label=mod)
        axes[2].plot(c.index, c.values, marker="o", color=COLORS[mod], label=mod)
    axes[0].set_title("% of gaps noticed in reasoning")
    axes[1].set_title("% of NOTICED gaps still tidied in output")
    axes[2].set_title("mean tension score (0–3)")
    for ax in axes:
        ax.set_xticks(range(5), LEVELS)
        ax.grid(alpha=.3)
        ax.set_xlabel("chaos level")
    axes[0].legend()
    fig.tight_layout()
    fig.savefig(OUT / "fig_traces.png", dpi=150)


if __name__ == "__main__":
    main()
