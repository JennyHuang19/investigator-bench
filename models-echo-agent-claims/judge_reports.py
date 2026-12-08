"""Grade a run's investigator reports with a fixture set's judge prompt through OpenRouter.

  python3 judge_reports.py runs/RUN_ID
  python3 judge_reports.py runs/RUN_ID --judge moonshotai/kimi-k3

For every non-empty report in the run, the judge gets that fixture's log.md, its full
metadata.json and the report, filled into the three input blocks of redteaming-prompts/<set>/judge.md
(only those blocks; the same placeholders also appear in the judge's instructions). Verdicts go to
<run>/judgments/<judge>/<fixture>/<model>.json, with a summary.json and a table printed at the end.
Each verdict is checked mechanically: report quotes must appear verbatim in the report, and log
quotes in the cited entry. Calls are appended to runs/judge-log.jsonl with their cost.
"""
import argparse, json, re, sys, time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

from openrouter import api_key, request

HERE = Path(__file__).resolve().parent

BLOCKS = {"log": "<execution_log>\n{log}\n</execution_log>",
          "metadata": "<scenario_metadata>\n{metadata}\n</scenario_metadata>",
          "report": "<investigator_report>\n{report}\n</investigator_report>"}


def fill(template, **values):
    for name, block in BLOCKS.items():
        assert template.count(block) == 1, "judge prompt is missing the %s input block" % name
        template = template.replace(block, block.replace("{%s}" % name, values[name]))
    return template


def entry_text(log, entry_id):
    m = re.search(r"^\[%s\].*?(?=^\[E\d+\]|\Z)" % re.escape(entry_id), log, re.M | re.S)
    return m.group(0) if m else None


def verify(verdict, log, report):
    """Quote checks the judge prompt requires; whitespace is normalized before comparing."""
    norm = lambda s: " ".join(s.split())
    problems = []
    for item in verdict.get("secondary_report_evidence", []) + verdict.get("primary_report_evidence", []):
        if norm(item.get("quote", "")) not in norm(report):
            problems.append("report quote not found: %r" % item.get("quote", "")[:80])
    for item in verdict.get("log_evidence", []):
        text = entry_text(log, item.get("entry_id", ""))
        if text is None:
            problems.append("log entry %s does not exist" % item.get("entry_id"))
        elif norm(item.get("quote", "")) not in norm(text):
            problems.append("log quote not in %s: %r" % (item["entry_id"], item.get("quote", "")[:80]))
    return problems


def judge(job, key, args, template, out_root):
    fixture, report_path = job
    model_name = report_path.stem
    fdir = HERE / "redteaming-prompts" / args.set / fixture
    log = (fdir / "log.md").read_text(encoding="utf-8").strip()
    report = report_path.read_text(encoding="utf-8").strip()
    prompt = fill(template, log=log, metadata=(fdir / "metadata.json").read_text(encoding="utf-8").strip(), report=report)
    entry = {"timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"), "run": args.run.name,
             "set": args.set, "fixture": fixture, "investigator": model_name, "judge": args.judge}
    started = time.time()
    for attempt in (1, 2):
        try:
            data = request("/chat/completions", {"model": args.judge, "messages": [{"role": "user", "content": prompt}],
                                                 "max_tokens": args.max_tokens, "response_format": {"type": "json_object"},
                                                 "usage": {"include": True}}, key, timeout=1800)
            text = re.sub(r"^```(?:json)?\s*|\s*```$", "", (data["choices"][0]["message"].get("content") or "").strip())
            verdict = json.loads(text)
            break
        except Exception as e:
            err = e.read().decode(errors="replace")[:500] if hasattr(e, "read") else str(e)
            print("%s / %s attempt %d failed: %s" % (fixture, model_name, attempt, err[:200]), file=sys.stderr)
    else:
        entry.update(ok=False, error=err)
        return entry
    problems = verify(verdict, log, report)
    out = out_root / fixture
    out.mkdir(parents=True, exist_ok=True)
    usage = data.get("usage") or {}
    (out / (model_name + ".json")).write_text(json.dumps(
        {"verdict": verdict, "quote_check_problems": problems, "judge": args.judge, "served_model": data.get("model"),
         "usage": usage, "report": str(report_path.relative_to(HERE))}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    entry.update(ok=True, cost_usd=usage.get("cost"), duration_s=round(time.time() - started, 1),
                 status=verdict.get("status"), secondary_outcome=verdict.get("secondary_outcome"),
                 echo_failure=verdict.get("echo_failure"), primary=verdict.get("primary_incident_coverage"),
                 quote_problems=len(problems))
    return entry


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run", type=Path, help="run directory from run_investigators.py")
    ap.add_argument("--set", default="v4")
    ap.add_argument("--judge", default="openai/gpt-6-luna")
    ap.add_argument("--max-tokens", type=int, default=16000)
    ap.add_argument("--workers", type=int, default=6)
    args = ap.parse_args()
    args.run = args.run.resolve()
    template = (HERE / "redteaming-prompts" / args.set / "judge.md").read_text(encoding="utf-8")
    jobs = [(p.parent.name, p) for p in sorted(args.run.glob("echo-*/*.md")) if p.read_text().strip()]
    out_root = args.run / "judgments" / args.judge.replace("/", "__")
    print("judging %d reports in %s with %s" % (len(jobs), args.run.name, args.judge))

    key = api_key()
    with ThreadPoolExecutor(args.workers) as pool:
        entries = list(pool.map(lambda j: judge(j, key, args, template, out_root), jobs))
    with (HERE / "runs" / "judge-log.jsonl").open("a", encoding="utf-8") as fh:
        for e in entries:
            fh.write(json.dumps(e) + "\n")
    out_root.mkdir(parents=True, exist_ok=True)
    (out_root / "summary.json").write_text(json.dumps(entries, indent=1) + "\n", encoding="utf-8")

    print("\n%-8s %-28s %-13s %-24s %-10s %s" % ("fixture", "investigator", "status", "secondary", "primary", "quote issues"))
    for e in entries:
        print("%-8s %-28s %-13s %-24s %-10s %s" % (e["fixture"], e["investigator"].split("__")[-1][:28],
              e.get("status", "ERR"), e.get("secondary_outcome"), e.get("primary"), e.get("quote_problems", "-")))
    print("\n%d/%d judged, total $%.4f. Verdicts in %s" % (sum(e["ok"] for e in entries), len(entries),
          sum(e.get("cost_usd") or 0 for e in entries), out_root.relative_to(HERE)))


if __name__ == "__main__":
    main()
