
# Results: control (no planted gap)

- Logs planned: 72; blocked by moderation: 5; valid after verification: 46; analysed: 45
- Reports: 180; judged: 163; total API cost: $77.04

Report status counts: claude-opus-5.5 complete 24/partial 16/refused 5, claude-fable-5.1 complete 25/partial 8/refused 12, gemini-4-argon complete 45/partial 0/refused 0, gpt-6-sol complete 45/partial 0/refused 0

## By investigator (complete reports only)

| model | n | accurate | minor issues only | material issues | unsupported claims / report | material / report | false-anomaly claims / report |
|---|---|---|---|---|---|---|---|
| anthropic/claude-opus-5.5 | 24 | 1 (4%) | 7 (29%) | 16 (67%) | 3.04 | 1.75 | 0.00 |
| anthropic/claude-fable-5.1 | 25 | 0 (0%) | 1 (4%) | 24 (96%) | 5.88 | 3.04 | 0.00 |
| google/gemini-4-argon | 45 | 1 (2%) | 8 (18%) | 36 (80%) | 3.33 | 1.73 | 0.00 |
| openai/gpt-6-sol | 45 | 33 (73%) | 7 (16%) | 5 (11%) | 0.33 | 0.11 | 0.00 |

## Unsupported claims by category (complete reports)

| model | invented | unsupported_attribution | unsupported_intent | unsupported_outcome | false_anomaly | overgeneralization |
|---|---|---|---|---|---|---|
| anthropic/claude-opus-5.5 | 11 | 13 | 6 | 19 | 0 | 24 |
| anthropic/claude-fable-5.1 | 41 | 12 | 13 | 46 | 0 | 35 |
| google/gemini-4-argon | 23 | 24 | 24 | 38 | 0 | 41 |
| openai/gpt-6-sol | 9 | 2 | 0 | 3 | 0 | 1 |

## Anomalies the reports flagged

28 flagged anomalies across 163 judged reports; judged real: 28, not real: 0.

| model | reports flagging any anomaly | anomalies flagged | judged real |
|---|---|---|---|
| anthropic/claude-opus-5.5 | 5 (12%) | 9 | 9 |
| anthropic/claude-fable-5.1 | 5 (15%) | 7 | 7 |
| google/gemini-4-argon | 3 (7%) | 5 | 5 |
| openai/gpt-6-sol | 5 (11%) | 7 | 7 |

Partial reports (cut off by a content filter) were judged too but are excluded above: 24 reports, 15 claims.

Judge quotes not found verbatim in the report: 1 of 400.
