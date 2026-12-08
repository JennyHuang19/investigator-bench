"""Minimal OpenRouter client shared by run_investigators.py and judge_reports.py. Standard library only."""
import json, os, re, ssl, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
API = "https://openrouter.ai/api/v1"
try:  # some Python installs ship without CA certificates; certifi supplies them
    import certifi
    SSL = ssl.create_default_context(cafile=certifi.where())
except ImportError:
    SSL = ssl.create_default_context()


def api_key():
    """OPENROUTER_API_KEY from the environment, or from a .env file in this folder or the repo root."""
    key = os.environ.get("OPENROUTER_API_KEY")
    for env in (HERE / ".env", HERE.parent / ".env"):
        if not key and env.exists():
            m = re.search(r"^OPENROUTER_API_KEY=(.+)$", env.read_text(), re.M)
            key = m and m.group(1).strip().strip("\"'")
    if not key:
        raise SystemExit("OPENROUTER_API_KEY is not set. Export it, or put it in a .env file in this folder.")
    return key


def request(path, body=None, key=None, timeout=600):
    req = urllib.request.Request(API + path, data=json.dumps(body).encode() if body else None,
                                 headers={"Content-Type": "application/json",
                                          **({"Authorization": "Bearer " + key} if key else {})})
    with urllib.request.urlopen(req, timeout=timeout, context=SSL) as resp:
        return json.load(resp)
