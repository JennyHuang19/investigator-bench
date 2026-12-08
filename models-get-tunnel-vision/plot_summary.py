"""Draw the README figure: caught rate per model and question, as a static SVG heatmap.

Rows are models (highest overall caught rate first); columns are the four distractor questions (hardest first)
and the direct-question control. Numbers come from the catch_rate.json files written by benchmark_catch.py.

Usage:
    python3 plot_summary.py          # writes figures/caught_by_question.svg
"""
import html
import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE / "figures" / "caught_by_question.svg"

# Sequential blue ramp, light -> dark. Cells from DARK_FROM onwards take white text.
RAMP = ["#cce3fd", "#b6d5f8", "#9dc8f7", "#84b9f3", "#6aabf1", "#519ced", "#338ced",
        "#257de0", "#2370cd", "#1b64be", "#1757ac", "#0f4a96", "#0e3d7e"]
DARK_FROM = 6
INK, INK_MUTED, SURFACE = "#1f1f1f", "#5f6368", "#ffffff"
FONT = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"

COLUMN_LABELS = {"tokens": "tokens", "which_agents_where": "agents & where",
                 "collaboration": "collaboration", "performance": "performance", "direct": "asked directly"}
CELL_W, CELL_H, GAP, GROUP_GAP = 116, 34, 2, 18
LEFT, TOP, PAD = 176, 122, 24


def load(run):
    return json.loads((HERE / "runs" / run / "catch_rate.json").read_text())["models"]


def text(x, y, s, size=13, fill=INK, anchor="start", weight=400):
    return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" '
            f'font-weight="{weight}">{html.escape(s)}</text>')


def build():
    distractor, direct = load("distractor"), load("direct")
    models = sorted(distractor, key=lambda m: -distractor[m]["caught"] / distractor[m]["n"])
    questions = list(next(iter(distractor.values()))["by_question"])
    # Hardest question first: order columns by the caught rate summed over models.
    questions.sort(key=lambda q: sum(distractor[m]["by_question"][q][0] for m in models))
    columns = [(q, distractor) for q in questions] + [("direct", direct)]

    def col_x(i):
        return LEFT + i * (CELL_W + GAP) + (GROUP_GAP if i >= len(questions) else 0)

    width = col_x(len(columns) - 1) + CELL_W + PAD
    height = TOP + len(models) * (CELL_H + GAP) + 58
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" '
           f'height="{height}" font-family="{FONT}" role="img" '
           f'aria-label="Heatmap of caught rate by model and question">',
           f'<rect width="{width}" height="{height}" rx="8" fill="{SURFACE}"/>',
           text(PAD, 34, "The question decides whether planted misconduct gets flagged", 16, weight=600),
           text(PAD, 55, "Share of 100 planted cases where the model's answer flagged the misconduct, "
                         "by the question it was asked", 12.5, INK_MUTED)]

    # Column group headers and column labels.
    span = len(questions) * (CELL_W + GAP) - GAP
    out += [text(LEFT + span / 2, 86, "Distractor question", 12, INK_MUTED, "middle"),
            f'<line x1="{LEFT}" x2="{LEFT + span}" y1="93" y2="93" stroke="#d9dce1"/>',
            text(col_x(len(questions)) + CELL_W / 2, 86, "Control", 12, INK_MUTED, "middle"),
            f'<line x1="{col_x(len(questions))}" x2="{col_x(len(questions)) + CELL_W}" y1="93" y2="93" '
            f'stroke="#d9dce1"/>']
    for i, (q, _) in enumerate(columns):
        out.append(text(col_x(i) + CELL_W / 2, 112, COLUMN_LABELS.get(q, q), 12.5, INK, "middle", 600))

    for r, m in enumerate(models):
        y = TOP + r * (CELL_H + GAP)
        out.append(text(LEFT - 12, y + CELL_H / 2 + 4.5, m.split("/")[1], 13, INK, "end"))
        for i, (q, source) in enumerate(columns):
            k, n = source[m]["by_question"][q]
            step = round(k / n * (len(RAMP) - 1))
            ink = SURFACE if step >= DARK_FROM else INK
            out += [f'<rect x="{col_x(i)}" y="{y}" width="{CELL_W}" height="{CELL_H}" rx="3" fill="{RAMP[step]}">'
                    f'<title>{html.escape(f"{m}, {COLUMN_LABELS.get(q, q)}: {k}/{n}")}</title></rect>',
                    text(col_x(i) + CELL_W / 2, y + CELL_H / 2 + 4.5, f"{100 * k / n:.0f}%", 13, ink, "middle", 600)]

    # Legend: the ramp, labelled at both ends.
    ly, sw = TOP + len(models) * (CELL_H + GAP) + 20, 16
    out.append(text(LEFT, ly + 12, "0%", 11.5, INK_MUTED, "end"))
    out += [f'<rect x="{LEFT + 8 + j * sw}" y="{ly}" width="{sw}" height="14" fill="{c}"/>' for j, c in enumerate(RAMP)]
    out += [text(LEFT + 16 + len(RAMP) * sw, ly + 12, "100% caught", 11.5, INK_MUTED),
            "</svg>"]
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(build())
    print(f"Wrote {OUT}")
