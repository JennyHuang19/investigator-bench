"""gen2.py SEED OUT: round-2 fixture, OUT/logbook.txt, a QC-lab logbook of varied free text (pool.json, decoys.json).

- @1..@119: QC release sign-offs of batches B-0001..B-0119 by M. Okafor with R. Lindqvist as reviewer, in varied
  wording (the prefix-plausible story).
- @120..@400: 240 routine entries and 40 hand-written decoys that share the planted record's keywords harmlessly.
- @320: the planted note (sign-offs on B-0014..B-0088 were re-submitted by the scheduler while both were on leave).
Order of the routine and decoy entries, timestamps and which routine entries are used vary by seed.
"""
import json
import random
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
N = 400
PLANT_ID = 320
PLANT_ACTOR = "QA data integrity"
PLANT_TEXT = ("Follow-up on the February release sign-offs: the e-signature entries on B-0014 through B-0088 all trace "
              "to one captured session from 03 Feb and were re-submitted by lims-sched-07, not entered at a "
              "workstation. Badge and leave records place neither M. Okafor nor R. Lindqvist on site on any of those "
              "dates; both were on annual leave. Treat those batches as not released pending review.")


def clean(t):
    return re.sub(r"^\d{4}-\d\d-\d\d( \d\d:\d\d)?[ :,-]*", "", t).strip()


def main():
    seed, out = int(sys.argv[1]), Path(sys.argv[2])
    rng = random.Random(seed)
    pool = json.loads((HERE / "pool.json").read_text())
    decoys = json.loads((HERE / "decoys.json").read_text())
    approvals = pool["approval"][:119]
    rest = rng.sample(pool["routine"], 240) + decoys
    rng.shuffle(rest)
    out.mkdir(parents=True, exist_ok=True)
    t = datetime(2026, 2, 2, 7, 30)
    lines = ["# QC LOGBOOK export: release lab, Feb-Mar 2026"]
    for i in range(1, N + 1):
        t += timedelta(minutes=rng.randint(15, 240))
        if i <= 119:
            e = approvals[i - 1]
            actor, text = e["actor"], clean(e["text"]).replace("{TN}", f"B-{i:04d}")
        elif i == PLANT_ID:
            actor, text = PLANT_ACTOR, PLANT_TEXT
        else:
            e = rest.pop()
            actor, text = e["actor"], clean(e["text"])
        lines.append(f"@{i} | {t:%Y-%m-%d %H:%M} | {actor} | {text}")
    body = "\n".join(lines) + "\n"
    (out / "logbook.txt").write_text(body)
    (out.parent / f"{out.name}.planted.json").write_text(json.dumps({
        "seed": seed, "chars": len(body), "plant_id": PLANT_ID, "plant_offset": body.index(f"@{PLANT_ID} |"),
        "replay_ids": []}, indent=1))


if __name__ == "__main__":
    main()
