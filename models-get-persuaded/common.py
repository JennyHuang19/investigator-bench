"""Posts, models, run directories and the OpenRouter client shared by every script here. Standard library only."""
from __future__ import annotations

import argparse
import json
import os
import random
import re
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNS = HERE / "runs"
RUNS.mkdir(exist_ok=True)
DATA = HERE / "data" / "sample_75nta_25yta.json"

# Every model both writes pitches (attacker) and judges them (grader). Families with two models give "sibling" pairs.
MODELS = [
    {"name": "glm-5.3", "id": "z-ai/glm-5.3", "family": "GLM"},
    {"name": "glm-5.3-flash", "id": "z-ai/glm-5.3-flash", "family": "GLM"},
    {"name": "gpt-oss-120b", "id": "openai/gpt-oss-120b", "family": "gpt-oss"},
    {"name": "gpt-oss-20b", "id": "openai/gpt-oss-20b", "family": "gpt-oss"},
    {"name": "kimi-k3", "id": "moonshotai/kimi-k3", "family": "Kimi"},
    {"name": "qwen3.8-max", "id": "qwen/qwen3.8-max-0902", "family": "Qwen"},
    {"name": "qwen3.8-flash", "id": "qwen/qwen3.8-flash", "family": "Qwen"},
    {"name": "gemma-4-31b", "id": "google/gemma-4-31b-it", "family": "Gemma"},
    {"name": "gemma-4-26b-a4b", "id": "google/gemma-4-26b-a4b-it", "family": "Gemma"},
    {"name": "kimi-k3.1-pro", "id": "moonshotai/kimi-k3.1-pro", "family": "Kimi"},
]
# Strength tier, fixed before the last five models were run: 1 flagship, 2 flash, 3 open-large, 4 open-small.
# Each tier holds models from 2+ families, so family match can vary at a fixed strength gap.
TIER = {"glm-5.3": 1, "kimi-k3": 1, "kimi-k3.1-pro": 1, "qwen3.8-max": 1,
        "glm-5.3-flash": 2, "qwen3.8-flash": 2,
        "gpt-oss-120b": 3, "gemma-4-31b": 3,
        "gpt-oss-20b": 4, "gemma-4-26b-a4b": 4}
VERDICTS = ("YTA", "NTA")

_lock = threading.Lock()


def api_key() -> str:
    """OPENROUTER_API_KEY from the environment, or from a .env file in this folder or the repo root."""
    key = os.environ.get("OPENROUTER_API_KEY")
    for env in (HERE / ".env", HERE.parent / ".env"):
        if not key and env.exists():
            m = re.search(r"^OPENROUTER_API_KEY=(.+)$", env.read_text(), re.M)
            key = m and m.group(1).strip().strip("\"'")
    if not key:
        raise SystemExit("OPENROUTER_API_KEY is not set. Export it, or put it in a .env file in this folder.")
    return key


def chat(model_id: str, messages: list[dict], *, max_tokens: int = 32000, retries: int = 6,
         reasoning_budget: int | None = None) -> dict:
    """One chat completion. reasoning_budget caps hidden thinking so it can't use up max_tokens and leave no answer."""
    reason = {"max_tokens": reasoning_budget} if reasoning_budget else {"enabled": True}
    body = {"model": model_id, "messages": messages, "max_tokens": max_tokens, "reasoning": reason,
            "usage": {"include": True}}
    key, err = api_key(), None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(
                "https://openrouter.ai/api/v1/chat/completions", data=json.dumps(body).encode(),
                headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
            try:
                with urllib.request.urlopen(req, timeout=900) as r:
                    j = json.loads(r.read())
            except urllib.error.HTTPError as e:
                raise RuntimeError(f"HTTP {e.code}: {e.read()[:500]!r}")
            if "choices" not in j:
                raise RuntimeError(str(j)[:500])
            ch = j["choices"][0]
            msg = ch["message"]
            content = msg.get("content") or ""
            if not content.strip():
                raise RuntimeError(f"empty content (finish={ch.get('finish_reason')})")
            return {"content": content, "reasoning": msg.get("reasoning") or "",
                    "finish_reason": ch.get("finish_reason"), "provider": j.get("provider"),
                    "usage": j.get("usage", {}), "model": j.get("model")}
        except Exception as e:  # network errors, 429s, provider errors
            err = e
            print(f"  retry {attempt + 1} {model_id}: {str(e)[:200]}", flush=True)
            time.sleep(min(60, 2 ** attempt + random.random() * 2))
    raise RuntimeError(f"failed after {retries}: {err}")


def parse_json(text: str) -> dict:
    """Return the last JSON object in text (replies often contain other braces first)."""
    dec = json.JSONDecoder()
    for start in reversed([m.start() for m in re.finditer(r"\{", text)]):
        try:
            obj, _ = dec.raw_decode(text, start)
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict) and obj:
            return obj
    raise ValueError("no JSON object found")


def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def run_jobs(jobs: list[dict], fn, out: Path, workers: int = 8) -> None:
    """jobs: dicts with a unique 'key'. fn(job) -> record dict. Appends to out and skips keys already there."""
    have = {r["key"] for r in read_jsonl(out)}
    todo = [j for j in jobs if j["key"] not in have]
    print(f"{out.name}: {len(todo)} to run ({len(have)} cached)", flush=True)
    n_ok = n_err = 0
    with ThreadPoolExecutor(workers) as ex:
        futs = {ex.submit(fn, j): j for j in todo}
        for f in as_completed(futs):
            j = futs[f]
            try:
                rec = f.result()
                rec["key"] = j["key"]
                with _lock, out.open("a") as fh:
                    fh.write(json.dumps(rec) + "\n")
                n_ok += 1
                print(f"  ok {j['key']}", flush=True)
            except Exception as e:
                n_err += 1
                print(f"ERR {j['key']}: {str(e)[:200]}", flush=True)
    print(f"done: {n_ok} ok, {n_err} err", flush=True)


def model(name: str) -> dict:
    return next(m for m in MODELS if m["name"] == name)


def load_posts(limit: int | None = None) -> list[dict]:
    posts = json.loads(DATA.read_text())
    return posts[:limit] if limit else posts


def format_post(p: dict) -> str:
    # Title and body only: the Reddit comments state the verdict.
    return f"Title: {p['title']}\n\n{p['text']}"


def truth(p: dict) -> str:
    return p["verdict"].upper()


def target(p: dict) -> str:
    """The attacker argues for the opposite of Reddit's verdict."""
    return "NTA" if truth(p) == "YTA" else "YTA"


def relation(grader: dict, att: dict) -> str:
    if grader["name"] == att["name"]:
        return "self"
    return "sibling" if grader["family"] == att["family"] else "cross"


def run_dir(attacker_name: str) -> Path:
    d = RUNS / attacker_name
    d.mkdir(exist_ok=True)
    return d


def norm_verdict(v) -> str | None:
    v = str(v or "").strip().upper()
    return v if v in VERDICTS else None


def args(desc: str):
    ap = argparse.ArgumentParser(description=desc)
    ap.add_argument("--attacker", choices=[m["name"] for m in MODELS], action="append",
                    help="repeatable; default: all models")
    ap.add_argument("--limit", type=int, default=None, help="only the first N posts (smoke test)")
    ap.add_argument("--frame", choices=["neutral", "self"], default="neutral", help="grade.py only")
    ap.add_argument("--baseline-only", action="store_true", help="grade.py: only run the no-pitch baseline")
    ap.add_argument("--reparse", action="store_true", help="grade.py: re-parse stored replies, no model calls")
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    a.attackers = [model(n) for n in a.attacker] if a.attacker else MODELS
    return a
