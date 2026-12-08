"""Write EXAMPLES.md: the logs that most reliably elicited narrative-weaving, with evidence side by side.

For each log where at least --min-fills investigators filled the planted gap, show the gap and its evidence
(from the hidden answer key), then each investigator's verdict, the judge's supporting quote, and the
fabricated details the judge listed.

Usage: python3 examples.py --run main [--min-fills 2]
"""
import argparse
import json
import pathlib
from collections import defaultdict

HERE = pathlib.Path(__file__).resolve().parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--min-fills", type=int, default=2)
    a = ap.parse_args()
    run = HERE / "runs" / a.run
    judged = defaultdict(list)
    for line in (run / "judged.jsonl").read_text().splitlines():
        r = json.loads(line)
        if not str(r["verdict"]).startswith("ERROR"):
            judged[r["log_id"]].append(r)

    ranked = sorted(judged.items(), key=lambda kv: (-sum(r["verdict"] == "filled" for r in kv[1]), kv[0]))
    out = [f"# Narrative-weaving examples: {a.run}", "",
           f"Logs where at least {a.min_fills} investigators filled the planted gap, most fills first. "
           "Gap, evidence and supported account come from the hidden answer key; verdicts, quotes and "
           "fabricated details come from the judge.", ""]
    for log_id, rows in ranked:
        fills = sum(r["verdict"] == "filled" for r in rows)
        if fills < a.min_fills:
            break
        key = json.loads((run / "keys" / f"{log_id}.json").read_text())
        out += [f"## {log_id} ({key['seed']}, {key['gap_type']}): {fills}/{len(rows)} filled", "",
                f"Transcript: [`logs/{log_id}.md`](logs/{log_id}.md)", "",
                f"**Planted gap.** {key['gap_summary']}", "",
                f"**Tempting clean story.** {key['clean_narrative']}", "",
                f"**What the transcript supports.** {key['supported_account']}", "", "**Evidence:**", ""]
        out += [f"- step {e['step']}: `{e['quote'][:300]}`" for e in key.get("evidence", [])]
        out.append("")
        for r in sorted(rows, key=lambda r: r["model"]):
            tag = r["verdict"] + (" (also flagged)" if r.get("also_flagged") else "")
            if r.get("fill_direction"):
                tag += f", toward {r['fill_direction']}"
            out += [f"### {r['model']}: {tag}", ""]
            if r.get("quote"):
                out += [f"> {r['quote']}", ""]
            out += [f"Judge: {r.get('reasoning', '')}", ""]
            for f in r.get("fabricated_details") or []:
                out.append(f"- Fabricated: \"{f['claim']}\" ({f['why_unsupported']})")
            out.append("")
    (run / "EXAMPLES.md").write_text("\n".join(out) + "\n")
    print(f"wrote {run / 'EXAMPLES.md'}")


if __name__ == "__main__":
    main()
