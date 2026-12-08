# investigator-bench

Benchmarks for auditing **investigator agents**: AI systems that read the record of an incident and report what
happened. Each folder covers one way such an agent can fail, with the data, code and results needed to test a new
model against it.

## Failure modes

| folder | failure mode | data | investigators benchmarked |
|---|---|---|---|
| [`models-fill-in-gaps/`](models-fill-in-gaps/) | The report smooths over missing or conflicting evidence and tells a clean story the record does not support. | 100 synthetic agent-incident transcripts with one planted gap each, plus 45 with none | claude-opus-5.5, claude-fable-5.1, gemini-4-argon, gpt-6-sol |

## What each folder contains

Every folder has a `README.md` with three sections:

1. **Task**: what the investigator is given, what it is asked to do, and how its output is scored.
2. **Data**: what the data is, where it came from, how much there is, and the format of each file.
3. **Results**: the models benchmarked so far, with the caveats needed to read the numbers.

Alongside it are the scripts that produced the data and results, and the raw outputs (model reports and judge
verdicts), so every number in the README can be recomputed.
