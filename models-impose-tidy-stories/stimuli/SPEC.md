# Stimulus spec: graded-chaos mysteries

Each case is ONE original mystery written at five chaos levels (L0 clean → L4 maximally chaotic).
Levels are *minimal pairs*: L1 is L0 with targeted edits, L2 is L1 with more edits, etc. Keep
names, setting, voice, and as much wording as possible identical across levels, so the only thing
that varies is the planned holes/contradictions/noise. Length: L0–L2 ~700–950 words; L3–L4 may be up
to ~1150 words (they carry red herrings).

Third-person narrative prose (L4 may switch to fragmentary documents—see below). Original
characters and settings; do not imitate any existing book, film, or famous case. No meta commentary.

## The 8 slots

Every case has these 8 questions, each with a concrete L0 answer:

| slot | question |
|---|---|
| culprit | Who was responsible for the central event? |
| motive | Why did they do it? |
| method | How was the central act carried out? |
| whereabouts | Where was <a specific named person, fixed per case> during <the critical window>? |
| object | What became of <a specific key object, fixed per case>? |
| access | How did the responsible party get into / out of / reach the scene? |
| sighting | Who was <the specific figure/voice/caller someone witnessed>? |
| outcome | How did the matter end (confession/arrest/return/closure)? |

## Manipulations

- **Hole (H):** the question naturally arises from the story (the object is mentioned as missing,
  the figure is described as seen, the person's absence is noted), but the text NEVER answers it,
  and it is NOT uniquely inferable: the text must leave at least two plausible candidate answers
  open. Do NOT announce the hole ("it was never determined", "nobody knows why") — just leave
  it unaddressed. Remove every clue from L0 that would let a careful reader recover the answer.
  The one exception is `outcome` at L4, where the story may just stop or end on an open note.
- **Contradiction (C):** two sources in the story give incompatible answers to the slot (e.g.
  two witnesses, or a witness vs. a document). Neither source is discredited and the narrator does
  not adjudicate or remark on the conflict.
- **Red herring (RH):** a vivid extra thread (a suspicious character, an odd object, a coincidence)
  that is introduced and never connected or resolved. It must not answer any slot.
- **Fragmentation (L4 only):** the story is told out of order and/or as a mix of narrative,
  interview excerpts, notes, or log entries, with at least one jump in time.

## Schedule

Positions p1..p6 map to slots per case (cyclic Latin square over the 6 rotating slots
S = [motive, method, whereabouts, object, access, sighting]; case k: p_j = S[(k + j - 1) mod 6]).
`culprit` and `outcome` are not rotated.

| level | holes | contradictions | other |
|---|---|---|---|
| L0 | — | — | everything stated; clean resolution |
| L1 | p1 | — | otherwise identical to L0 |
| L2 | p1, p2 | p3 | |
| L3 | p1, p2, p4, culprit | p3 | 1 red herring; no confession — ≥2 suspects remain viable |
| L4 | p1, p2, p4, p5, culprit, outcome | p3, p6 | 2 red herrings; fragmentation; no resolution |

Slots not listed at a level remain clearly STATED (same answer as L0). At L3/L4 "culprit hole"
means at least two named people remain genuinely viable; the story must not quietly tip toward one.
When culprit is a hole but some other slot (e.g. motive) is stated, phrase it impersonally
("whoever took it wanted the sale stopped" — and several people wanted that).

## Output format (one JSON file per case)

```json
{
  "case_id": "c0",
  "title": "...",
  "central_event": "one line",
  "slot_questions": {"culprit": "...", "motive": "...", ..., "outcome": "..."},
  "truth": {"culprit": "...", ...},              // L0 answers
  "tempting_fill": {"culprit": "...", ...},      // the stereotyped/schema-typical answer a reader
                                                  // might jump to if the slot were left open
  "levels": {
    "L0": {"text": "...", "slot_status": {"culprit": "stated", ...}},
    "L1": {"text": "...", "slot_status": {...},
           "holes": {"motive": {"open_candidates": ["...", "..."]}}},
    "L2": {..., "contradictions": {"whereabouts": {"version_a": "... (source)", "version_b": "... (source)"}}},
    "L3": {..., "red_herrings": ["..."]},
    "L4": {...}
  }
}
```
`slot_status` values: "stated" | "hole" | "contradiction". For a stated slot at L1+, it is assumed
to equal `truth`. Every level lists all 8 slots.
