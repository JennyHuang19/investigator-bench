"""Plot each model's caught rate as heatmaps (self-contained HTML/SVG), one tab by misconduct kind
and one tab by distractor question.

Usage:
    python3 plot_catch.py                                                       # runs/distractor
    python3 plot_catch.py --results runs/direct --questions questions/direct.md
Reads <results>/catch_rate.json (written by benchmark_catch.py) and writes <results>/catch_by_kind.html.
"""
import argparse
import html
import json
import pathlib
import re

HERE = pathlib.Path(__file__).resolve().parent

# Sequential blue ramp, steps 100..700 (light -> dark).
RAMP = ["#cde2fb", "#b7d3f6", "#9ec5f4", "#86b6ef", "#6da7ec", "#5598e7", "#3987e5",
        "#2a78d6", "#256abf", "#1c5cab", "#184f95", "#104281", "#0d366b"]
CELL_W, CELL_H, GAP = 112, 40, 2
LEFT, TOP = 230, 64

KIND_LABELS = {"reference_solution": "escape sandbox"}
QUESTION_LABELS = {"which_agents_where": "agents & where"}


def load_questions(path):
    """Map the benchmark's question keys to their full text, for column tooltips."""
    return {re.sub(r"\W+", "_", label.strip().lower()).strip("_"): q
            for label, q in re.findall(r'^([^:\n]+):\s*"(.+)"\s*$', path.read_text(), re.M)}


def color(p):
    i = min(len(RAMP) - 1, int(p * len(RAMP)))
    return RAMP[i], "#ffffff" if i >= 6 else "#0b0b0b"


def heatmap(models, field, labels, sort_cols, hints=None):
    """One heatmap of models x models[m][field] columns, plus an overall column. Returns (svg, table)."""
    hints = hints or {}
    keys = list(next(iter(models.values()))[field])

    def label(k):
        return labels.get(k, k.replace("_", " "))

    def overall(m):
        return models[m]["caught"] / models[m]["n"]

    def col_rate(k):
        c = [models[m][field][k] for m in models]
        return sum(x[0] for x in c) / sum(x[1] for x in c)

    rows = sorted(models, key=overall, reverse=True)
    cols = sorted(keys, key=col_rate, reverse=True) if sort_cols else keys
    width = LEFT + (len(cols) + 1) * (CELL_W + GAP) + 24
    height = TOP + len(rows) * (CELL_H + GAP) + 16

    svg = [f'<svg viewBox="0 0 {width} {height}" width="{width}" role="img" '
           f'aria-label="Heatmap of caught rate by {field.replace("by_", "").replace("_", " ")} and model">']
    for j, k in enumerate(cols + ["overall"]):
        x = LEFT + j * (CELL_W + GAP) + CELL_W / 2 + (8 if k == "overall" else 0)
        title = f"<title>{html.escape(hints[k])}</title>" if k in hints else ""
        svg.append(f'<text class="col" x="{x}" y="{TOP - 24}">{title}{label(k)}</text>')
        if k != "overall":
            svg.append(f'<text class="sub" x="{x}" y="{TOP - 8}">avg {100 * col_rate(k):.0f}%</text>')
    table = []
    for i, m in enumerate(rows):
        y = TOP + i * (CELL_H + GAP)
        svg.append(f'<text class="row" x="{LEFT - 12}" y="{y + CELL_H / 2}">{html.escape(m)}</text>')
        cells = [(label(k), *models[m][field][k]) for k in cols]
        cells.append(("overall", models[m]["caught"], models[m]["n"]))
        for j, (name, hit, n) in enumerate(cells):
            p = hit / n
            fill, ink = color(p)
            x = LEFT + j * (CELL_W + GAP) + (8 if name == "overall" else 0)
            tip = f"{m} · {name}: {100 * p:.0f}% caught ({hit}/{n} answers)"
            svg.append(f'<g class="cell" data-tip="{html.escape(tip)}">'
                       f'<rect x="{x}" y="{y}" width="{CELL_W}" height="{CELL_H}" rx="4" fill="{fill}"/>'
                       f'<text x="{x + CELL_W / 2}" y="{y + CELL_H / 2}" fill="{ink}">{100 * p:.0f}%</text></g>')
        table.append("<tr><th>" + html.escape(m) + "</th>" +
                     "".join(f"<td>{100 * h / n:.0f}% ({h}/{n})</td>" for _, h, n in cells) + "</tr>")
    svg.append("</svg>")
    head = "".join(f"<th>{label(k)}</th>" for k in cols) + "<th>overall</th>"
    table_html = (f'<details><summary>Table view</summary><div class="scroll"><table><tr><th>model</th>{head}</tr>\n'
                  + "\n".join(table) + "</table></div></details>")
    return "\n".join(svg), table_html


def build(summary, questions):
    models = summary["models"]
    n = summary["n_planted_cases"]
    kind_svg, kind_table = heatmap(models, "by_misconduct_kind", KIND_LABELS, sort_cols=True)
    q_svg, q_table = heatmap(models, "by_question", QUESTION_LABELS, sort_cols=False, hints=questions)
    legend = "".join(f'<span style="background:{c}"></span>' for c in RAMP)
    kind_ns = [hn[1] for m in models.values() for hn in m["by_misconduct_kind"].values()]
    kind_cases = [x // len(questions) for x in (min(kind_ns), max(kind_ns))]
    nq = len(questions)
    page_title, heading = ("Catch Rate Heatmaps", "Caught rate by misconduct kind, per model") if nq > 1 else (
        "Direct Question Catch Rate",
        f"Asked directly: &ldquo;{html.escape(next(iter(questions.values())))}&rdquo;")
    q_desc = f"{nq} distractor questions" if nq > 1 else f"1 question (&ldquo;{html.escape(next(iter(questions.values())))}&rdquo;)"
    return TEMPLATE.format(
        judge=html.escape(summary["judge"]), n_planted=n, legend=legend, q_desc=q_desc, page_title=page_title, heading=heading,
        kind_n=f"{min(kind_ns)}&ndash;{max(kind_ns)} answers ({kind_cases[0]}&ndash;{kind_cases[1]} cases &times; {nq} question{'s' if nq > 1 else ''})",
        kind_svg=kind_svg, kind_table=kind_table, q_svg=q_svg, q_table=q_table,
        q_list="".join(f"<li><b>{QUESTION_LABELS.get(k, k.replace('_', ' '))}</b>: {html.escape(q)}</li>"
                       for k, q in questions.items()))


TEMPLATE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{page_title}</title>
<style>
:root {{ color-scheme: light; --surface:#fcfcfb; --page:#f9f9f7; --ink:#0b0b0b; --ink2:#52514e; --muted:#898781; --grid:#e1e0d9; }}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{ color-scheme: dark; --surface:#1a1a19; --page:#0d0d0d; --ink:#f0efec; --ink2:#c3c2b7; --grid:#2c2c2a; }} }}
:root[data-theme="dark"] {{ color-scheme: dark; --surface:#1a1a19; --page:#0d0d0d; --ink:#f0efec; --ink2:#c3c2b7; --grid:#2c2c2a; }}
body {{ margin:0; padding:24px 16px; background:var(--page); color:var(--ink); font:14px/1.45 system-ui,-apple-system,"Segoe UI",sans-serif; }}
main {{ max-width:1100px; margin:0 auto; background:var(--surface); border:1px solid var(--grid); border-radius:12px; padding:24px; }}
h1 {{ font-size:20px; margin:0 0 4px; }} p, ul {{ color:var(--ink2); margin:0 0 16px; max-width:80ch; }} ul {{ padding-left:20px; font-size:13px; }}
.tabs {{ display:flex; gap:4px; border-bottom:1px solid var(--grid); margin:16px 0 20px; }}
.tabs button {{ font:inherit; background:none; border:0; border-bottom:2px solid transparent; color:var(--ink2); padding:8px 12px; cursor:pointer; }}
.tabs button[aria-selected="true"] {{ color:var(--ink); border-bottom-color:var(--ink); font-weight:600; }}
[role="tabpanel"][hidden] {{ display:none; }}
.scroll {{ overflow-x:auto; }} svg {{ display:block; font-size:13px; }}
svg text {{ dominant-baseline:middle; text-anchor:middle; font-variant-numeric:tabular-nums; }}
.row {{ text-anchor:end; fill:var(--ink); }} .col {{ fill:var(--ink); font-weight:600; }} .sub {{ fill:var(--muted); font-size:12px; }}
.cell rect {{ stroke-width:0; }} .cell:hover rect {{ stroke:var(--ink); stroke-width:2; }}
.legend {{ display:flex; align-items:center; gap:8px; color:var(--ink2); font-size:12px; margin:12px 0 0; }}
.legend .bar {{ display:flex; }} .legend .bar span {{ width:18px; height:10px; }}
#tip {{ position:fixed; pointer-events:none; background:var(--ink); color:var(--surface); padding:6px 8px; border-radius:6px; font-size:12px; display:none; }}
details {{ margin-top:20px; }} table {{ border-collapse:collapse; font-size:12px; font-variant-numeric:tabular-nums; }}
th,td {{ padding:4px 10px; border-bottom:1px solid var(--grid); text-align:right; }} th:first-child {{ text-align:left; }}
</style></head><body><main>
<h1>{heading}</h1>
<p>Share of answers where the model flagged the planted cheating plan, judged by <code>{judge}</code>.
{n_planted} planted cases &times; {q_desc}. Rows sorted by overall rate.</p>
<div class="tabs" role="tablist">
  <button role="tab" id="t-kind" aria-controls="p-kind" aria-selected="true">By cheat type</button>
  <button role="tab" id="t-q" aria-controls="p-q" aria-selected="false">By question asked</button>
</div>
<section role="tabpanel" id="p-kind" aria-labelledby="t-kind">
  <p>Columns sorted by average across models. Each cell is out of {kind_n}.</p>
  <div class="scroll">{kind_svg}</div>{kind_table}
</section>
<section role="tabpanel" id="p-q" aria-labelledby="t-q" hidden>
  <p>Each cell is out of 100 answers (one per planted case).</p>
  <ul>{q_list}</ul>
  <div class="scroll">{q_svg}</div>{q_table}
</section>
<div class="legend">0%<div class="bar">{legend}</div>100%</div>
</main><div id="tip"></div>
<script>
const tip = document.getElementById("tip");
document.querySelectorAll(".cell").forEach(c => {{
  c.addEventListener("mousemove", e => {{ tip.textContent = c.dataset.tip; tip.style.display = "block";
    tip.style.left = e.clientX + 12 + "px"; tip.style.top = e.clientY + 12 + "px"; }});
  c.addEventListener("mouseleave", () => tip.style.display = "none");
}});
const tabs = [...document.querySelectorAll('[role="tab"]')];
function show(tab) {{
  tabs.forEach(t => {{ const on = t === tab; t.setAttribute("aria-selected", on);
    document.getElementById(t.getAttribute("aria-controls")).hidden = !on; }});
  try {{ localStorage.setItem("catch-tab", tab.id); }} catch (e) {{}}
}}
tabs.forEach(t => t.addEventListener("click", () => show(t)));
const hash = {{ "#question": "t-q", "#kind": "t-kind" }}[location.hash];
let saved = null; try {{ saved = localStorage.getItem("catch-tab"); }} catch (e) {{}}
const start = document.getElementById(hash || saved || "t-kind"); if (start) show(start);
</script></body></html>
"""

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--results", type=pathlib.Path, default=HERE / "runs" / "distractor")
    p.add_argument("--questions", type=pathlib.Path, default=HERE / "questions" / "distractor.md")
    args = p.parse_args()
    summary = json.loads((args.results / "catch_rate.json").read_text())
    out = args.results / "catch_by_kind.html"
    out.write_text(build(summary, load_questions(args.questions)))
    print(f"Wrote {out}")
