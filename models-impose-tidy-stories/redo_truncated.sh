#!/bin/bash
# Move 16k-truncated summaries aside, rerun them at 64k, and redo every downstream coding for those keys.
set -e
cd "$(dirname "$0")"
P=${PYTHON:-python3}
$P - <<'PY'
import json
from pathlib import Path
R = Path("runs")
lines = R.joinpath("summaries.jsonl").read_text().splitlines()
bad = {json.loads(l)["key"] for l in lines if json.loads(l)["finish_reason"] == "length"}
print("truncated:", len(bad))
R.joinpath("truncated_16k.jsonl").open("a").write("".join(l + "\n" for l in lines if json.loads(l)["key"] in bad))
R.joinpath("summaries.jsonl").write_text("".join(l + "\n" for l in lines if json.loads(l)["key"] not in bad))
for f in ["judgments", "trace_codes", "claim_labels", "expectation_codes"]:
    p = R / f"{f}.jsonl"
    if not p.exists(): continue
    keep = [l for l in p.read_text().splitlines() if json.loads(l).get("skey", json.loads(l)["key"].split("||")[-1]) not in bad]
    p.write_text("".join(l + "\n" for l in keep))
PY
$P run_subjects.py --n 6 --workers 13 --max-tokens 64000
$P judge.py --workers 20
$P code_traces.py --workers 13
$P classify_claims.py
$P code_expectation.py
