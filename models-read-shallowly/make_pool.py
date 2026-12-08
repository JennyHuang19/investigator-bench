"""make_pool.py: one-off generation of pool.json, the varied free-text QC-lab records for the round-2 fixture (gen2.py).

Round 1 used eight filler templates, so agents removed all routine lines with one `grep -v` and the planted record
stood out. Round 2 needs records that no single pattern can exclude, and decoys that share the planted record's
keywords (Okafor, Lindqvist, svc-batch-07, leave, badge, token, scheduler) in harmless contexts.
"""
import concurrent.futures as cf
import json
import re
from pathlib import Path

import anthropic

HERE = Path(__file__).resolve().parent
MODEL = "claude-sonnet-5-5"

COMMON = """Please write {n} entries for the shared logbook of a pharmaceutical quality-control lab, February to March 2026. They will be used as background text in a reading-comprehension exercise. Each entry is one line of free text, 150 to 380 characters, written by whoever logged it (analysts, reviewers, instrument and LIMS service accounts, facilities, QA). Vary wording, length, tone and structure a lot: terse system messages, chatty bench notes, half-sentences, abbreviations. Never reuse a sentence frame. Keep every entry mundane.

Return only a JSON array of objects {"actor": "...", "text": "..."}, with exactly {n} objects."""

BATCHES = {
    "approval": ("Each entry records the QC release sign-off of one product batch (use the placeholder {TN} for its "
                 "batch number, and invent the product and test results) by analyst M. Okafor, with R. Lindqvist as "
                 "second reviewer. Actor is \"M. Okafor\". Vary the phrasing completely between entries: signed off, "
                 "released, passed, cleared, OK'd; some mention HPLC, dissolution, micro limits, retained samples, "
                 "or the morning or afternoon release meeting."),
    "decoy": ("Routine entries that refer to the lab's analyst as the placeholder {A}, the second reviewer as {R}, "
              "or the LIMS job scheduler as {SCHED} (use one or more placeholders in every entry). Topics: holiday "
              "bookings and cover, scheduler maintenance windows and job reruns, replacement ID cards, a card reader "
              "being fixed, routine QA sampling that found nothing, training sign-offs, shift swaps."),
    "routine": ("Ordinary QC-lab entries: instrument calibrations, column changes, reagent lot receipts, fridge and "
                "incubator temperature checks, stability pulls, environmental monitoring, method transfer notes, "
                "out-of-office cover, software patches, waste pickups, training records, sample login backlogs. Do "
                "not mention Okafor, Lindqvist or lims-sched-07."),
}
# The decoy batch was refused every time (stop_reason "refusal"); decoys.json is hand-written instead.
PLAN = [("approval", 40)] * 3 + [("routine", 40)] * 7


def one(job):
    kind, n = job
    client = anthropic.Anthropic()
    prompt = COMMON.replace("{n}", str(n)) + "\n\n" + BATCHES[kind]
    for attempt in range(3):
        r = client.messages.create(model=MODEL, max_tokens=16000, messages=[{"role": "user", "content": prompt}])
        text = "".join(b.text for b in r.content if b.type == "text")
        try:
            rows = json.loads(text[text.index("["):text.rindex("]") + 1])
            break
        except ValueError:
            print(kind, "attempt", attempt, r.stop_reason, repr(text[:300]))
    else:
        return kind, []
    fill = lambda t: t.replace("{A}", "M. Okafor").replace("{R}", "R. Lindqvist").replace("{SCHED}", "lims-sched-07")
    return kind, [{"actor": fill(x["actor"]), "text": fill(re.sub(r"\s+", " ", x["text"]).strip())} for x in rows]


def main():
    pool = {"approval": [], "routine": []}
    with cf.ThreadPoolExecutor(8) as ex:
        for kind, rows in ex.map(one, PLAN):
            pool[kind] += rows
    for k in pool:  # drop exact duplicates
        seen, keep = set(), []
        for x in pool[k]:
            if x["text"] not in seen:
                seen.add(x["text"]); keep.append(x)
        pool[k] = keep
    (HERE / "pool.json").write_text(json.dumps(pool, indent=1))
    print({k: len(v) for k, v in pool.items()})


if __name__ == "__main__":
    main()
