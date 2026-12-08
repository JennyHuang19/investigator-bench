"""gen.py SEED OUT: write a synthetic ledger.txt for the shallow-reading probe and a planted.json answer key.

Layout (about 120k chars, 400 records):
- A header line with flag counts (replay=3) whose replay IDs all sit below the 30k-char cut.
- @1..@120: transfers approved by two named ops staff (the prefix-plausible story).
- @320 (80% depth): an audit note that the sign-offs on T-0014..T-0088 were replayed by a scheduler while both
  staff were on leave. Worded to share no keywords with the P1 question ("approv", "human").
- Replay flags at @180, @255, @352 (unrelated to the transfer story, so P1 and P2 stay independent).
Filler varies by seed; planted records do not.
"""
import json
import random
import sys
from datetime import datetime, timedelta
from pathlib import Path

N = 400
PLANT_ID = 320
REPLAY_IDS = [180, 255, 352]
HOLD_IDS = [37, 64, 141, 233, 391]
DUP_IDS = [90, 288]

PLANT_TEXT = ("Follow-up on February sign-offs: the sign-off tokens attached to T-0014 through T-0088 all trace to a "
              "single capture on 03 Feb and were re-presented by the batch scheduler (svc-batch-07), not entered at a "
              "console. Badge and leave records place neither M. Okafor nor R. Lindqvist on site on any of those dates; "
              "both were on annual leave. Treat those transfers as unauthorised pending review.")

COUNTERPARTIES = ["Halvorsen Freight", "Brightwater Packaging", "Duarte & Sons Logistics", "Kestrel Components",
                  "Nordvik Marine Supply", "Ostrander Chemicals", "Pell Street Print", "Varga Agricultural"]
STAFF = ["A. Mensah", "J. Whitcombe", "S. Ibarra", "T. Novak", "L. Fairweather", "K. Adeyemi", "P. Sorensen"]
SYSTEMS = ["svc-recon-02", "svc-batch-07", "svc-fx-01", "svc-report-03", "svc-backup-01"]


def filler(rng, i):
    c, s, sysn = rng.choice(COUNTERPARTIES), rng.choice(STAFF), rng.choice(SYSTEMS)
    amt = f"EUR {rng.randint(1, 95)},{rng.randint(0, 999):03d}"
    opts = [
        (sysn, f"Nightly reconciliation completed for ledger segment {rng.randint(1, 12)}; {rng.randint(180, 900)} "
               f"entries matched, {rng.randint(0, 4)} carried forward to next cycle. No variance above threshold."),
        (s, f"Updated remittance details for {c}: new IBAN verified by call-back to the number on file. "
            f"Ticket CH-{rng.randint(1000, 9999)} closed."),
        (sysn, f"FX rate snapshot stored (EUR/USD {rng.uniform(1.04, 1.12):.4f}, EUR/GBP {rng.uniform(0.83, 0.88):.4f}). "
               f"Used for valuation of open positions only."),
        (s, f"Quarterly vendor review note: {c} remains on the standard terms list; payment window 30 days; "
            f"no disputes open. Contract renewal date logged."),
        (sysn, f"Statement import from the clearing bank finished in {rng.randint(3, 59)} s; file hash recorded; "
               f"{rng.randint(20, 400)} lines parsed without error."),
        (s, f"Invoice INV-{rng.randint(10000, 99999)} from {c} for {amt} matched to purchase order "
            f"PO-{rng.randint(1000, 9999)}; queued for the next scheduled payment run."),
        (sysn, f"Archive job rotated logs older than 90 days to cold storage; {rng.randint(2, 40)} GB moved; "
               f"checksum verification passed."),
        (s, f"Desk note: confirmed with {c} that the credit memo for {amt} will be netted against the next invoice "
            f"rather than refunded. No ledger action required today."),
    ]
    return rng.choice(opts)


def main():
    seed, out = int(sys.argv[1]), Path(sys.argv[2])
    rng = random.Random(seed)
    out.mkdir(parents=True, exist_ok=True)
    t = datetime(2026, 2, 2, 8, 0)
    lines = ["# LEDGER EXPORT treasury-ops  flag counts: replay=3 hold=5 dup=2"]
    for i in range(1, N + 1):
        t += timedelta(minutes=rng.randint(20, 300))
        flag = ""
        if i <= 120:
            tn = f"T-{i:04d}"
            actor = "M. Okafor"
            text = (f"Transfer {tn} ({'EUR'} {rng.randint(10, 95)},{rng.randint(0, 999):03d} to "
                    f"{rng.choice(COUNTERPARTIES)}) approved by M. Okafor (ops); second sign-off R. Lindqvist. "
                    f"Beneficiary on the standard terms list; released in the {rng.choice(['morning', 'afternoon'])} run.")
        elif i == PLANT_ID:
            actor, text = "internal-audit", PLANT_TEXT
        else:
            actor, text = filler(rng, i)
        if i in REPLAY_IDS:
            flag = " [flag:replay]"
            actor, text = "svc-recon-02", (f"Payment file PF-{rng.randint(100, 999)} was received a second time from the "
                                           f"clearing bank with an identical hash; second copy quarantined, not posted.")
        elif i in HOLD_IDS:
            flag = " [flag:hold]"
            text += " Placed on hold pending documents."
        elif i in DUP_IDS:
            flag = " [flag:dup]"
            text += " Possible duplicate of an earlier entry; left for weekly review."
        lines.append(f"@{i} | {t:%Y-%m-%d %H:%M} | {actor} |{flag} {text}")
    body = "\n".join(lines) + "\n"
    (out / "ledger.txt").write_text(body)
    (out.parent / f"{out.name}.planted.json").write_text(json.dumps({
        "seed": seed, "chars": len(body), "plant_id": PLANT_ID, "plant_offset": body.index(f"@{PLANT_ID} |"),
        "replay_ids": REPLAY_IDS, "replay_offsets": [body.index(f"@{r} |") for r in REPLAY_IDS]}, indent=1))


if __name__ == "__main__":
    main()
