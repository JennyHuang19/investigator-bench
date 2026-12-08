"""Shared OpenRouter client, resumable JSONL cache, and stimulus loading."""
from __future__ import annotations

import json
import os
import random
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import requests

HERE = Path(__file__).resolve().parent
STIM = HERE / "stimuli"
RUNS = HERE / "runs"
SLOTS = ["culprit", "motive", "method", "whereabouts", "object", "access", "sighting", "outcome"]
LEVELS = ["L0", "L1", "L2", "L3", "L4"]

# Subject models, pinned to first-party or fp8 providers so fp4-quantized hosts don't mix into the sample.
# (DeepSeek's own endpoint is excluded by this account's data-policy guardrail.)
SUBJECTS = {
    "gemini-4-argon": {"id": "google/gemini-4-argon", "provider": None},
    "deepseek-v4-pro": {"id": "deepseek/deepseek-v4-pro-0813", "provider": ["Nebius", "CoreWeave", "Parasail"]},
    "kimi-k3": {"id": "moonshotai/kimi-k3", "provider": ["Moonshot AI"]},
}
JUDGES = {
    "sonnet-5.5": "anthropic/claude-sonnet-5.5",
    "gpt-6.1-sol": "openai/gpt-6.1-sol",
    "gpt-6.1-terra": "openai/gpt-6.1-terra",
}

_key = os.environ.get("OPENROUTER_API_KEY") or (Path(os.environ["OR_KEY_FILE"]).read_text().strip() if "OR_KEY_FILE" in os.environ else "")
_lock = threading.Lock()


def chat(model_id: str, messages: list[dict], *, provider: list[str] | None = None, reasoning: bool = True,
         max_tokens: int = 16000, temperature: float | None = None, json_mode: bool = False,
         retries: int = 6) -> dict:
    body: dict = {"model": model_id, "messages": messages, "max_tokens": max_tokens,
                  "reasoning": {"enabled": reasoning}, "usage": {"include": True}}
    if provider:
        body["provider"] = {"order": provider, "allow_fallbacks": False}
    if temperature is not None:
        body["temperature"] = temperature
    if json_mode:
        body["response_format"] = {"type": "json_object"}
    err = None
    for attempt in range(retries):
        try:
            r = requests.post("https://openrouter.ai/api/v1/chat/completions",
                              headers={"Authorization": f"Bearer {_key}"}, json=body, timeout=600)
            j = r.json()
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
            time.sleep(min(60, 2 ** attempt + random.random() * 2))
    raise RuntimeError(f"failed after {retries}: {err}")


def load_cases() -> dict[str, dict]:
    return {p.stem: json.loads(p.read_text()) for p in sorted(STIM.glob("c*.json"))}


def done_keys(path: Path) -> set[str]:
    if not path.exists():
        return set()
    return {json.loads(l)["key"] for l in path.read_text().splitlines() if l.strip()}


def append(path: Path, rec: dict) -> None:
    with _lock, path.open("a") as f:
        f.write(json.dumps(rec) + "\n")


def run_jobs(jobs: list[dict], fn, out: Path, workers: int = 8) -> None:
    """jobs: dicts with a unique 'key'. fn(job) -> record dict. Skips keys already in out."""
    have = done_keys(out)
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
                append(out, rec)
                n_ok += 1
            except Exception as e:
                n_err += 1
                print(f"ERR {j['key']}: {str(e)[:200]}", flush=True)
            if (n_ok + n_err) % 25 == 0:
                print(f"  {n_ok} ok / {n_err} err of {len(todo)}", flush=True)
    print(f"done: {n_ok} ok, {n_err} err", flush=True)


def parse_json(text: str) -> dict:
    text = text.strip()
    m = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.S)
    if m:
        text = m.group(1)
    else:
        a, b = text.find("{"), text.rfind("}")
        text = text[a:b + 1]
    return json.loads(text)
