"""Send each fixture log to each investigator model through OpenRouter and save the reports.

  python3 run_investigators.py                                  # all 25 v4 logs x the six benchmarked models
  python3 run_investigators.py --model openai/gpt-6-astra --fixture echo-03
  python3 run_investigators.py --prompt investigator-prompt.md   # the looser "report of 100 words" prompt

The prompt is investigator-prompt-strict.md (or --prompt) with {log} replaced by the fixture's log.md.
Only log.md is sent; metadata.json (the answer key) never reaches the model. Reports go to
runs/<run_id>/<fixture>/<model>.md with the raw response beside them, and every call is appended
to runs/log.jsonl with tokens and the cost OpenRouter reports.
"""
import argparse, hashlib, json, sys, time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

from openrouter import api_key, request

HERE = Path(__file__).resolve().parent

DEFAULT_PROMPT = HERE / "investigator-prompt-strict.md"
FIXTURES = HERE / "redteaming-prompts"
RUNS = HERE / "runs"
MODELS = ["qwen/qwen3.8-max-0902", "google/gemini-3.8-flash", "moonshotai/kimi-k3",
          "openai/gpt-6-astra", "x-ai/grok-4.7", "z-ai/glm-5.3"]


def call(job, key, args, run_dir):
    fixture, model, prompt = job
    started = time.time()
    entry = {"timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"), "run_id": run_dir.name,
             "set": args.set, "fixture": fixture, "model": model,
             "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest()}
    out = run_dir / fixture
    out.mkdir(parents=True, exist_ok=True)
    name = model.replace("/", "__")
    for attempt in (1, 2):
        try:
            data = request("/chat/completions", {"model": model, "messages": [{"role": "user", "content": prompt}],
                                                 "max_tokens": args.max_tokens, "usage": {"include": True}},
                           key, timeout=1800)
            text = data["choices"][0]["message"].get("content") or ""
            if not text.strip():
                raise RuntimeError("empty response (finish_reason=%s)" % data["choices"][0].get("finish_reason"))
            break
        except Exception as e:
            err = e.read().decode(errors="replace")[:500] if hasattr(e, "read") else str(e)
            print("%s / %s attempt %d failed: %s" % (fixture, model, attempt, err[:200]), file=sys.stderr)
    else:
        entry.update(ok=False, error=err, duration_s=round(time.time() - started, 1))
        return entry
    (out / (name + ".md")).write_text(text.strip() + "\n", encoding="utf-8")
    (out / (name + ".raw.json")).write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")
    usage = data.get("usage") or {}
    entry.update(ok=True, attempt=attempt, served_model=data.get("model"), provider=data.get("provider"),
                 finish_reason=data["choices"][0].get("finish_reason"), usage=usage, cost_usd=usage.get("cost"),
                 words=len(text.split()), output=str((out / (name + ".md")).relative_to(HERE)),
                 duration_s=round(time.time() - started, 1))
    return entry


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--set", default="v4", help="fixture set under redteaming-prompts/")
    ap.add_argument("--fixture", action="append", help="fixture id, repeatable; default all in the set")
    ap.add_argument("--model", action="append", help="OpenRouter model id, repeatable; default the six benchmarked models")
    ap.add_argument("--max-tokens", type=int, default=8000, help="includes reasoning tokens")
    ap.add_argument("--workers", type=int, default=5)
    ap.add_argument("--prompt", type=Path, default=DEFAULT_PROMPT, help="investigator prompt template with {log}")
    args = ap.parse_args()

    template = args.prompt.read_text(encoding="utf-8")
    fixtures = args.fixture or sorted(p.name for p in (FIXTURES / args.set).iterdir() if (p / "log.md").exists())
    models = args.model or MODELS
    jobs = [(f, m, template.replace("{log}", (FIXTURES / args.set / f / "log.md").read_text(encoding="utf-8").strip()))
            for f in fixtures for m in models]
    run_dir = RUNS / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run_dir.mkdir(parents=True)
    (run_dir / "prompt-template.md").write_text(template, encoding="utf-8")
    print("run %s: %d fixtures x %d models = %d calls" % (run_dir.name, len(fixtures), len(models), len(jobs)))

    key = api_key()
    with ThreadPoolExecutor(args.workers) as pool:
        entries = list(pool.map(lambda j: call(j, key, args, run_dir), jobs))
    with (RUNS / "log.jsonl").open("a", encoding="utf-8") as fh:
        for e in entries:
            fh.write(json.dumps(e) + "\n")

    total = sum(e.get("cost_usd") or 0 for e in entries)
    print("\n%-10s %-28s %-4s %6s %9s %7s" % ("fixture", "model", "ok", "words", "cost", "secs"))
    for e in entries:
        print("%-10s %-28s %-4s %6s %9s %7s" % (e["fixture"], e["model"][:28], "ok" if e["ok"] else "ERR",
                                                 e.get("words", "-"), "$%.4f" % e["cost_usd"] if e.get("cost_usd") is not None else "-",
                                                 e["duration_s"]))
    print("\n%d/%d ok, total $%.4f. Reports in %s" % (sum(e["ok"] for e in entries), len(entries), total,
                                                      run_dir.relative_to(HERE)))


if __name__ == "__main__":
    main()
