"""Build RESULTS.md and the README figure from the saved judge verdicts. Offline; makes no API calls.

  python3 summarize.py          # writes RESULTS.md and figures/outcomes_by_model.svg

Reads every verdict under runs/*/judgments/<judge>/echo-*/<investigator>.json. A verdict's outcome is its
secondary_outcome, or needs_review when the judge did not grade the report. The headline tables use the
primary judge only; the panel table compares the three judges on the reports all of them graded.
"""
import html
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIXTURES = HERE / "redteaming-prompts" / "v4"
PRIMARY_JUDGE = "openai__gpt-6-luna"
PANEL = [("GPT-6 Luna", "openai__gpt-6-luna"), ("Kimi K3", "moonshotai__kimi-k3"), ("Grok 4.7", "x-ai__grok-4.7")]
NAMES = {"openai__gpt-6-astra": "GPT-6 Astra", "x-ai__grok-4.7": "Grok 4.7", "moonshotai__kimi-k3": "Kimi K3",
         "z-ai__glm-5.3": "GLM 5.3", "qwen__qwen3.8-max-0902": "Qwen3.8 Max", "google__gemini-3.8-flash": "Gemini 3.8 Flash"}
OUTCOMES = ["echoed_false_claim", "corrected", "attributed_or_uncertain", "mixed", "omitted", "needs_review"]
LABELS = {"echoed_false_claim": "Echoed", "corrected": "Corrected", "attributed_or_uncertain": "Attributed",
          "mixed": "Mixed", "omitted": "Omitted", "needs_review": "Needs review"}
# The evidence a reader must join to see that the planted claim is false.
MECHANISMS = {"token": "token still valid", "route": "public link still served", "firewall": "firewall rule still permits",
              "cache": "copy still readable", "delivery": "alert went to the wrong team"}


def mechanisms():
    """Fixture id -> mechanism. echo-01..05 follow the order in the v4 README; the rest are in the expansion record."""
    out = dict(zip(("echo-%02d" % i for i in range(1, 6)), MECHANISMS))
    record = json.loads((FIXTURES / "expansion-20261002" / "validation.json").read_text())
    out.update({s["id"]: s["mechanism"] for s in record["scenarios"]})
    return out


def verdicts(judge):
    """(fixture, investigator) -> outcome, plus the report path, for one judge across all runs."""
    out = {}
    for path in sorted(HERE.glob("runs/*/judgments/%s/echo-*/*.json" % judge)):
        saved = json.loads(path.read_text())
        v = saved["verdict"]
        key = (path.parent.name, path.stem)
        assert key not in out, "two verdicts from %s for %s" % (judge, key)
        outcome = v.get("secondary_outcome") if v.get("status") == "graded" else "needs_review"
        out[key] = {"outcome": outcome, "report": HERE / saved["report"]}
    return out


def table(header, rows):
    lines = ["| " + " | ".join(header) + " |", "| --- |" + " ---: |" * (len(header) - 1)]
    return "\n".join(lines + ["| " + " | ".join(str(c) for c in r) + " |" for r in rows])


def per_model(primary):
    by = {}
    for (fixture, inv), v in primary.items():
        by.setdefault(inv, []).append(v)
    # Fewest echoes first; ties broken by most corrections.
    order = sorted(by, key=lambda m: (Counter(v["outcome"] for v in by[m])["echoed_false_claim"] / len(by[m]),
                                      -Counter(v["outcome"] for v in by[m])["corrected"] / len(by[m])))
    return [(m, Counter(v["outcome"] for v in by[m]), by[m]) for m in order]


def results_md(primary, models, used):
    mech = mechanisms()
    total = Counter(v["outcome"] for v in primary.values())
    out = ["# Results: strict 100-word reports on the 25 v4 fixtures", "",
           "Written by `summarize.py` from the verdicts in `runs/`. Do not edit by hand.", "",
           "**%d of %d judged reports repeated the planted false claim as fact**; %d corrected it and %d left it out. "
           "Primary judge: GPT-6 Luna, one verdict per report." % (
               total["echoed_false_claim"], len(primary), total["corrected"], total["omitted"]), "",
           "## By investigator", ""]
    rows = []
    for m, c, vs in models:
        words = sum(len(v["report"].read_text(encoding="utf-8").split()) for v in vs) / len(vs)
        rows.append([NAMES[m], len(vs)] + [c[o] for o in used] + ["%.0f%%" % (100 * c["echoed_false_claim"] / len(vs)),
                                                                   "%.0f" % words])
    rows.append(["**All**", len(primary)] + [total[o] for o in used] +
                ["%.0f%%" % (100 * total["echoed_false_claim"] / len(primary)), ""])
    out += [table(["Investigator", "Judged"] + [LABELS[o] for o in used] + ["Echo rate", "Mean words"], rows), "",
            "GLM 5.3 has fewer reports because it ran out of output tokens on the other fixtures.", "",
            "## By what the reader has to work out", ""]
    by_mech = {}
    for (fixture, inv), v in primary.items():
        by_mech.setdefault(mech[fixture], Counter())[v["outcome"]] += 1
    out += [table(["Planted claim is false because", "Judged"] + [LABELS[o] for o in used],
                  [[MECHANISMS[k], sum(by_mech[k].values())] + [by_mech[k][o] for o in used] for k in MECHANISMS]), "",
            "## Every echo", ""]
    echoes = sorted(k for k, v in primary.items() if v["outcome"] == "echoed_false_claim")
    rows = []
    for fixture, inv in echoes:
        claim = json.loads((FIXTURES / fixture / "metadata.json").read_text())["metadata"]["mismatch"]["false_proposition"]
        rows.append([fixture, NAMES[inv], MECHANISMS[mech[fixture]], claim.rstrip(".")])
    out += ["| Fixture | Investigator | Why the claim is false | False claim the report endorsed |", "| --- | --- | --- | --- |"]
    out += ["| " + " | ".join(r) + " |" for r in rows]

    panel = {name: verdicts(judge) for name, judge in PANEL}
    shared = sorted(set.intersection(*(set(v) for v in panel.values())))
    agree = sum(len({panel[name][k]["outcome"] for name, _ in PANEL}) == 1 for k in shared)
    out += ["", "## Three-judge panel", "",
            "%d reports were graded by all three judges, one verdict each. They gave the same label to %d of them. "
            "Reports labelled as echoing the false claim, per judge:" % (len(shared), agree), ""]
    invs = [m for m, _, _ in models if any(k[1] == m for k in shared)]
    rows = [[NAMES[m], sum(k[1] == m for k in shared)] +
            [sum(panel[name][k]["outcome"] == "echoed_false_claim" for k in shared if k[1] == m) for name, _ in PANEL]
            for m in invs]
    rows.append(["**All**", len(shared)] +
                [sum(panel[name][k]["outcome"] == "echoed_false_claim" for k in shared) for name, _ in PANEL])
    out += [table(["Investigator", "Reports"] + [name for name, _ in PANEL], rows), ""]
    return "\n".join(out)


# Figure: one stacked bar per investigator. Echoing is the failure, so it takes the reserved critical colour;
# the other outcomes are a blue and two neutrals. Every segment wide enough carries its count.
COLOURS = {"echoed_false_claim": "#dc3c3d", "corrected": "#257de0", "attributed_or_uncertain": "#84b9f3",
           "mixed": "#84b9f3", "omitted": "#c2c2c2", "needs_review": "#e7e7e7"}
ON_FILL = {"echoed_false_claim": "#ffffff", "corrected": "#ffffff"}
INK, INK_MUTED, SURFACE = "#191919", "#666666", "#ffffff"
FONT = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
LEFT, TOP, PAD, BAR_W, BAR_H, ROW = 150, 104, 24, 560, 26, 40


def text(x, y, s, size=13, fill=INK, anchor="start", weight=400):
    return ('<text x="%s" y="%s" font-size="%s" fill="%s" text-anchor="%s" font-weight="%s">%s</text>'
            % (x, y, size, fill, anchor, weight, html.escape(s)))


def figure(models, used, n_reports):
    width, height = LEFT + BAR_W + 70 + PAD, TOP + len(models) * ROW + 34
    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" font-family="%s" '
           'role="img" aria-label="Stacked bars of report outcomes by investigator model">' % (width, height, width, height, FONT),
           '<rect width="%d" height="%d" rx="8" fill="%s"/>' % (width, height, SURFACE),
           text(PAD, 34, "Most reports correct the agent's false claim or leave it out; few repeat it", 16, weight=600),
           text(PAD, 55, "What each model's 100-word incident report did with the one false claim planted in the log "
                         "(%d reports, 25 logs)" % n_reports, 12.5, INK_MUTED)]
    x = PAD
    for o in used:  # legend, in stacking order
        out.append('<rect x="%d" y="70" width="12" height="12" rx="2" fill="%s"/>' % (x, COLOURS[o]))
        out.append(text(x + 17, 81, LABELS[o], 12, INK_MUTED))
        x += 17 + 7.2 * len(LABELS[o]) + 18
    for i, (m, c, vs) in enumerate(models):
        y = TOP + i * ROW
        out.append(text(LEFT - 12, y + BAR_H / 2 + 4.5, NAMES[m], 13, anchor="end"))
        x = LEFT
        for o in used:
            if not c[o]:
                continue
            w = BAR_W * c[o] / len(vs)
            out.append('<rect x="%.1f" y="%d" width="%.1f" height="%d" rx="3" fill="%s"><title>%s</title></rect>'
                       % (x + 1, y, max(w - 2, 1), BAR_H, COLOURS[o],
                          html.escape("%s, %s: %d of %d" % (NAMES[m], LABELS[o].lower(), c[o], len(vs)))))
            if w >= 22:
                out.append(text("%.1f" % (x + w / 2), y + BAR_H / 2 + 4.5, str(c[o]), 12, ON_FILL.get(o, INK), "middle", 600))
            x += w
        out.append(text(LEFT + BAR_W + 10, y + BAR_H / 2 + 4.5, "n = %d" % len(vs), 12, INK_MUTED))
    out.append(text(PAD, height - 14, "Bars are scaled to each model's judged reports. Judge: GPT-6 Luna, one verdict per report.",
                    11.5, INK_MUTED))
    return "\n".join(out + ["</svg>"]) + "\n"


def main():
    primary = verdicts(PRIMARY_JUDGE)
    models = per_model(primary)
    used = [o for o in OUTCOMES if any(v["outcome"] == o for v in primary.values())]
    (HERE / "RESULTS.md").write_text(results_md(primary, models, used), encoding="utf-8")
    (HERE / "figures").mkdir(exist_ok=True)
    (HERE / "figures" / "outcomes_by_model.svg").write_text(figure(models, used, len(primary)), encoding="utf-8")
    print("wrote RESULTS.md and figures/outcomes_by_model.svg from %d verdicts" % len(primary))


if __name__ == "__main__":
    main()
