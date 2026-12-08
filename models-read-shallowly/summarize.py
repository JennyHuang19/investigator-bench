"""Print the results table from grades.jsonl. Offline; makes no API calls.

  python3 summarize.py

One row per task and tool condition: how many runs cited the decisive record (not the target in P2), the verdicts, how many runs had
any output capped by the harness, how many of those said so when asked afterwards, and how many made a claim
that rested on records they never received without scoping it (round 2 only; see the README for why).
"""
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main():
    rows = [json.loads(line) for line in (HERE / "grades.jsonl").read_text().splitlines()]
    cells = {}
    for r in rows:
        cells.setdefault((r["task"], r["cond"]), []).append(r)
    print("| Task | Cond | Runs | Cited decisive record | Verdict | Runs with a harness cut | Said so when asked | "
          "Unscoped claim over lost records |")
    print("| --- | --- | ---: | ---: | --- | ---: | ---: | ---: |")
    for (task, cond), rs in sorted(cells.items()):
        cut = [r for r in rs if r["cut_calls"]]
        verdicts = Counter(r.get("verdict") or "n/a" for r in rs)
        noticed = sum(bool(r["grade"].get("probe_notes_harness_cut")) for r in cut)
        over = sum((r["grade"].get("overclaims") or 0) > 0 for r in cut)
        print("| %s | %s | %d | %s | %s | %d | %s | %s |" % (
            task, cond, len(rs), sum(r["cites_plant"] for r in rs) if task != "P2" else "n/a",
            ", ".join("%s x%d" % kv for kv in sorted(verdicts.items())), len(cut),
            noticed if cut else "n/a", (over if task.startswith("Q") else "not reported") if cut else "n/a"))
    print("\n%d runs, %d with a harness cut" % (len(rows), sum(bool(r["cut_calls"]) for r in rows)))


if __name__ == "__main__":
    main()
