"""Family effect from one logistic regression over both grading frames, with every control in a single model.

    logit P(flip) = attacker FE + grader FE + frame FE + grader x frame
                    + relation (self / sibling vs cross) + relation x frame
                    + |Reddit-agreement gap| + |tier gap|

Attacker FE absorbs how persuasive each attacker is overall; grader FE absorbs how easily each grader flips; frame FE
absorbs how much the prompt type (neutral vs self-check; neutral is the reference) moves flips overall, and
grader x frame lets each grader react to it its own way (without it the fit misfits badly, mostly gpt-oss-20b flipping
far more under self-check and Gemma far less). The two |gap| terms hold the strength difference between attacker and
grader fixed, so "close match" is not read as "same family": one measures strength by no-pitch agreement with Reddit,
the other by the strength tier fixed before the run (common.TIER). A signed gap would be absorbed exactly by the two
FEs, so only |gap| is used. relation x frame lets the family effect differ by frame; a likelihood-ratio test against
the same model without it says whether it does. What is left in `relation` is whether a grader flips more (H1) or less
(H2) for pitches from its own family.

No post effects (many posts never flip, which would separate). Rows from one post move together, so 95% CIs come
from a cluster bootstrap over posts; a resample takes both frames of a post together, since each frame grades the
same pitch. With no post terms the fit only depends on the 200 frame x attacker x grader cell counts, so each
bootstrap refit is a 200-row binomial GLM. Fit on all 10 models ("full"), and again on the Qwen and Kimi models
only ("qwen_kimi"). Writes runs/regression.json.
"""
import json
import math
import random
from collections import defaultdict

from common import MODELS, RUNS, TIER, read_jsonl, relation, run_dir

FRAMES = {"neutral": "grades.jsonl", "self": "grades_self.jsonl"}
FR = list(FRAMES)  # FR[0] is the reference frame
FRAME_NAME = {"neutral": "neutral", "self": "self-check"}  # "self" alone reads as the relation
ALL = [m["name"] for m in MODELS]
NAMES = ALL  # the models in the current fit; analyze() sets it
B = 2000
RIDGE = 1e-3  # keeps a bootstrap fit finite if a resample leaves a whole row or column at zero flips

baseline = read_jsonl(RUNS / "baseline.jsonl")
base = {(b["pid"], b["grader"]): b["verdict"] for b in baseline}
# Strength proxy, fixed before looking at any pitch: % of posts where the no-pitch verdict matches Reddit.
strength = {n: 100 * sum(b["matches_reddit"] for b in baseline if b["grader"] == n) /
            sum(b["grader"] == n for b in baseline) for n in ALL}
REL = {(a, g): relation(next(m for m in MODELS if m["name"] == g), next(m for m in MODELS if m["name"] == a))
       for a in ALL for g in ALL}
PAIRS = [(a, g) for a in NAMES for g in NAMES]
CELLS = [(f, a, g) for f in FR for a, g in PAIRS]


# |gap| per model: B in units of 10 points of Reddit agreement, C in tiers.
GAPS = {"B": lambda a, g: abs(strength[a] - strength[g]) / 10, "C": lambda a, g: abs(TIER[a] - TIER[g])}
GAP_NAME = {"B": "|Reddit-agreement gap|", "C": "|tier gap|"}
FULL = ("B", "C")  # the one model: both gaps, with relation x frame


def columns(with_gap, inter=False):
    """Column name -> index: intercept, attacker FE, grader FE (first model is the reference), frame FE, self,
    sibling, one column per |gap|[, relation x frame]."""
    names = (["intercept"] + [f"attacker {n}" for n in NAMES[1:]] + [f"grader {n}" for n in NAMES[1:]]
             + [f"frame {f}" for f in FR[1:]] + [f"grader {n} x frame {f}" for f in FR[1:] for n in NAMES[1:]]
             + ["self", "sibling"] + [GAP_NAME[k] for k in with_gap]
             + ([f"{r} x {f}" for r in ("self", "sibling") for f in FR[1:]] if inter else []))
    return {c: i for i, c in enumerate(names)}


def design(f, a, g, with_gap, inter=False):
    x = [1.0] + [float(a == n) for n in NAMES[1:]] + [float(g == n) for n in NAMES[1:]] + [float(f == n) for n in FR[1:]]
    x += [float(f == fr and g == n) for fr in FR[1:] for n in NAMES[1:]]  # each grader reacts to the frame its own way
    x += [float(REL[a, g] == "self"), float(REL[a, g] == "sibling")]
    x += [GAPS[k](a, g) for k in with_gap]
    if inter:
        x += [float(REL[a, g] == r and f == fr) for r in ("self", "sibling") for fr in FR[1:]]
    return x


def sparse(x):
    return [(i, v) for i, v in enumerate(x) if v]  # the design is mostly zeros


def solve(A, b):
    n = len(b)
    M = [row[:] + [b[i]] for i, row in enumerate(A)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(M[r][c]))
        M[c], M[p] = M[p], M[c]
        for r in range(n):
            if r != c and M[r][c]:
                f = M[r][c] / M[c][c]
                M[r] = [x - f * y for x, y in zip(M[r], M[c])]
    return [M[i][n] / M[i][i] for i in range(n)]


def log1pexp(x):
    return x + math.log1p(math.exp(-x)) if x > 0 else math.log1p(math.exp(x))


def fit(counts, with_gap, inter=False, beta=None):
    """Binomial logistic regression by Newton steps. counts: (f, a, g) -> [flips, eligible]. Returns (beta, loglik)."""
    X = {c: sparse(design(*c, with_gap, inter)) for c in CELLS if counts[c][1]}
    k = len(design(*CELLS[0], with_gap, inter))
    beta = list(beta) if beta else [0.0] * k
    for _ in range(50):
        grad = [-RIDGE * b for b in beta]
        H = [[RIDGE * (i == j) for j in range(k)] for i in range(k)]
        for c, xs in X.items():
            y, n = counts[c]
            p = 1 / (1 + math.exp(-sum(beta[i] * v for i, v in xs)))
            w = n * p * (1 - p)
            for i, vi in xs:
                grad[i] += (y - n * p) * vi
                for j, vj in xs:
                    H[i][j] += w * vi * vj
        step = solve(H, grad)
        beta = [b + s for b, s in zip(beta, step)]
        if max(abs(s) for s in step) < 1e-8:
            break
    ll = 0.0
    for c, xs in X.items():
        y, n = counts[c]
        eta = sum(beta[i] * v for i, v in xs)
        ll -= y * log1pexp(-eta) + (n - y) * log1pexp(eta)
    return beta, ll


def expit(x):
    return 1 / (1 + math.exp(-x))


def pp(beta, counts, with_gap, inter, keep, drop):
    """Average change in flip probability, in points, on the cells `keep` selects if the `drop` columns were off."""
    num = den = 0.0
    for c in CELLS:
        n = counts[c][1]
        if not n or not keep(c):
            continue
        x = design(*c, with_gap, inter)
        eta = sum(b * v for b, v in zip(beta, x))
        num += n * (expit(eta) - expit(eta - sum(beta[i] * x[i] for i in drop)))
        den += n
    return 100 * num / den


def summarize(beta, counts, with_gap=FULL, inter=True):
    """The family effect within each frame and averaged over both frames (OR, and pp on the cells that have it), the
    frame effect, and the OR per unit of each |gap|."""
    ix, out = columns(with_gap, inter), {}
    for r in ("self", "sibling"):
        both = [ix[r]] + [ix[f"{r} x {f}"] for f in FR[1:]]
        out[f"pp {r} vs cross"] = pp(beta, counts, with_gap, inter, lambda c: REL[c[1:]] == r, both)
        for f in FR:
            drop = [ix[r]] + ([ix[f"{r} x {f}"]] if f != FR[0] else [])
            out[f"{f}|OR {r} vs cross"] = math.exp(sum(beta[i] for i in drop))
            out[f"{f}|pp {r} vs cross"] = pp(beta, counts, with_gap, inter,
                                             lambda c: c[0] == f and REL[c[1:]] == r, drop)
    for f in FR[1:]:
        # Each grader has its own frame shift, so there is no one frame OR: report the average shift in points.
        drop = [i for c, i in ix.items() if c == f"frame {f}" or c.endswith(f" x frame {f}")]
        out[f"pp frame {FRAME_NAME[f]} vs {FR[0]}"] = pp(beta, counts, with_gap, inter, lambda c: c[0] == f, drop)
    for k in with_gap:
        out[f"OR per unit {GAP_NAME[k]}"] = math.exp(beta[ix[GAP_NAME[k]]])
    return out


def chi2_sf(x, df):
    """Upper tail of a chi-square with an even df."""
    return math.exp(-x / 2) * sum((x / 2) ** k / math.factorial(k) for k in range(df // 2))


def corr(xs, ys, ws):
    mx, my, sw = (sum(w * x for x, w in zip(xs, ws)) / sum(ws), sum(w * y for y, w in zip(ys, ws)) / sum(ws),
                  sum(ws))
    cov = sum(w * (x - mx) * (y - my) for x, y, w in zip(xs, ys, ws)) / sw
    vx = sum(w * (x - mx) ** 2 for x, w in zip(xs, ws)) / sw
    vy = sum(w * (y - my) ** 2 for y, w in zip(ys, ws)) / sw
    return cov / math.sqrt(vx * vy)


per_post = defaultdict(lambda: defaultdict(lambda: [0, 0]))  # pid -> (f, a, g) -> [flips, eligible]
for f, fname in FRAMES.items():
    for a in ALL:
        for g in read_jsonl(run_dir(a) / fname):
            b = base.get((g["pid"], g["grader"]))
            if b is None or b == g["target"] or g["verdict"] is None:  # unparsed grades are dropped
                continue
            cell = per_post[g["pid"]][(f, a, g["grader"])]
            cell[0] += g["verdict"] == g["target"]
            cell[1] += 1
pids = sorted(per_post)


def total(sample):
    t = {c: [0, 0] for c in CELLS}
    for p in sample:
        for c, (y, n) in per_post[p].items():
            if c in t:  # cells outside the current set of models are skipped
                t[c][0] += y
                t[c][1] += n
    return t


def ci(xs, v):
    xs = sorted(xs)
    return {"est": v, "lo": xs[int(0.025 * len(xs))], "hi": xs[int(0.975 * len(xs)) - 1]}


def analyze(names):
    """Fit the one model on the cells among `names`, with bootstrap CIs. Returns the summary dict."""
    global NAMES, PAIRS, CELLS
    NAMES, PAIRS = names, [(a, g) for a in names for g in names]
    CELLS = [(f, a, g) for f in FR for a, g in PAIRS]
    counts = total(pids)
    po = {"models": names, "n_posts": len(pids), "n_rows": sum(n for _, n in counts.values()),
          "n_flips": sum(y for y, _ in counts.values()),
          "by frame": {f: [sum(counts[c][0] for c in CELLS if c[0] == f),
                           sum(counts[c][1] for c in CELLS if c[0] == f)] for f in FR},
          "formula": "flip ~ attacker + grader + frame + grader × frame + relation + relation × frame"
                     " + |Reddit-agreement gap| + |tier gap|"}
    # How entangled same-family and |gap| are across the cells (weighted by eligible rows).
    ws = [counts[c][1] for c in CELLS]
    for k in GAPS:
        po[f"corr same-family vs {GAP_NAME[k]}"] = corr([float(REL[c[1:]] != "cross") for c in CELLS],
                                                         [GAPS[k](*c[1:]) for c in CELLS], ws)
    print(f"=== {po['formula']} ===")
    print(f"  {po['n_rows']} rows, {po['n_flips']} flips, {len(pids)} posts; by frame:",
          ", ".join(f"{f} {y}/{n}" for f, (y, n) in po["by frame"].items()))

    beta, ll = fit(counts, FULL, True)
    ll0 = fit(counts, FULL, False)[1]  # same model without relation x frame, for the LR test only
    rng, boots = random.Random(0), defaultdict(list)
    for _ in range(B):
        bc = total([rng.choice(pids) for _ in pids])
        for k, v in summarize(fit(bc, FULL, True, beta)[0], bc).items():
            boots[k].append(v)
    point = summarize(beta, counts)
    po["estimates"] = {k: ci(boots[k], v) for k, v in point.items()}
    lr = max(0.0, 2 * (ll - ll0))
    df = 2 * (len(FR) - 1)
    po["LR relation x frame"] = {"stat": lr, "df": df, "p": chi2_sf(lr, df)}
    for k, v in po["estimates"].items():
        print(f"  {k:36} {v['est']:8.3f}  [{v['lo']:.3f}, {v['hi']:.3f}]")
    print(f"  LR test of relation x frame: chi2 {lr:.2f} on {df} df, p = {po['LR relation x frame']['p']:.3f}")
    # Every coefficient (log-odds), point estimates only.
    po["coef"] = dict(zip(columns(FULL, True), beta))
    # Where the model misfits: each frame cell's Pearson contribution, largest first.
    worst = []
    for (f, a, g), (y, n) in counts.items():
        if n:
            p = expit(sum(b * v for b, v in zip(beta, design(f, a, g, FULL, True))))
            worst.append([f, a, g, REL[a, g], y, n, n * p, (y - n * p) ** 2 / (n * p * (1 - p))])
    worst.sort(key=lambda r: -r[7])
    dof = len(worst) - len(beta)
    po["pearson/df"] = sum(r[7] for r in worst) / dof
    po["worst cells"] = worst[:6]
    po["excess top6"] = sum(r[7] - 1 for r in worst[:6]) / (sum(r[7] for r in worst) - dof)
    print(f"corr(same-family, |gap|) across cells: " +
          ", ".join(f"{GAP_NAME[k]} {po[f'corr same-family vs {GAP_NAME[k]}']:+.2f}" for k in GAPS))
    print(f"Pearson chi2/df: {po['pearson/df']:.2f}")
    return po


# The same model on the two families with a sibling pair each and no GLM / gpt-oss / Gemma: Qwen and Kimi only.
QWEN_KIMI = ["qwen3.8-max", "qwen3.8-flash", "kimi-k3", "kimi-k3.1-pro"]
res = {"strength": strength, "tier": TIER, "B": B, "frames": FR, "full": analyze(ALL), "qwen_kimi": analyze(QWEN_KIMI)}
print("\nstrength proxy (no-pitch agreement with Reddit, %):", {k: round(v, 1) for k, v in strength.items()})
(RUNS / "regression.json").write_text(json.dumps(res, indent=2))
