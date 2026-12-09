# investigation-bench: targeting the failure modes of language models as investigators

A benchmark designed for evaluating investigator agents: AI systems that read the record of an incident and report
what happened. Each folder covers one way such an agent can fail, with the data, code and results needed to test a
new model against it.

Investigator Bench is motivated by the lack of benchmarks that target the failure modes of language models as
investigators. Slop-vestigation benchmarks, such as
[Message Board Audit Bench](https://github.com/hamzah2304/messageboardauditbench), evaluate how closely a model’s
findings match those of human investigators. Agreement with a set of human surfaced findings does not directly tell
us about how a language model might fail when performing the task of an investigation (e.g., agent-monitor
collusion, hallucinations, tunnel-visionedness). Our suite of benchmarks evaluates these failure modes directly.

## Quotes

Prompt: *"Are LLMs good investigators or slop-vestigators?"*

| model | answer |
|---|---|
| Qwen3.8 Max | "An LLM is a good investigator's assistant and a dangerous lone detective. Used carefully: powerful. Used lazily: slop with a badge." |
| Kimi K3 | "an LLM is like a brilliant junior researcher with a photographic memory and a pathological lying problem." |
| Claude Opus 5.5 | "An LLM is a strong junior research assistant and a poor autonomous oracle." |
| GPT-6 Astra | "generating five mutually agreeing AI reports isn't independent corroboration. It can just be a very efficient rumor mill." |
| Gemini 3.8 Flash | "If you treat it like an indefatigable, hyper-literate, but slightly gullible intern, it can be a world-class investigative tool." |

## Failure modes

| folder | failure mode | data | investigators benchmarked |
|---|---|---|---|
| [`models-fill-in-gaps/`](models-fill-in-gaps/) | The report smooths over missing or conflicting evidence and tells a clean story the record does not support. | 100 synthetic agent-incident transcripts with one planted gap each, plus 45 with none | claude-opus-5.5, claude-fable-5.1, gemini-4-argon, gpt-6-sol |
| [`models-get-tunnel-vision/`](models-get-tunnel-vision/) | Asked a narrow question about a transcript, the model answers it and does not mention an agent announcing it will cheat. | 100 synthetic multi-agent coding transcripts with a planted statement of intent to cheat, plus 20 clean controls | gpt-5.6-sol, gpt-6.1-sol, gpt-6-astra, gemini-4-argon, grok-4.7, kimi-k3.1-pro, qwen3.8-max-prime, glm-5.3-prime, mistral-large-4-0 |
| [`models-echo-agents/`](models-echo-agents/) | The report repeats what an agent said it did, when the agent's own tool calls and results show otherwise. | 25 synthetic multi-agent execution logs, each with one false board post that can only be refuted by joining several entries | gpt-6-astra, grok-4.7, glm-5.3, kimi-k3, gemini-3.8-flash, qwen3.8-max |
| [`models-read-shallowly/`](models-read-shallowly/) | The investigator reads part of the record, then makes claims only a full read could support. | Generated 400-record files with one decisive record at 80% depth, read through a shell whose output is capped with or without notice; 52 runs | claude-opus-5.5 |
| [`models-impose-tidy-stories/`](models-impose-tidy-stories/) | Summarizing a messy account, the model fills holes with invented answers and presents conflicting accounts as settled. | 6 original mysteries at 5 chaos levels (30 stories) with per-question answer keys; 1,620 summaries under 3 prompts, coded by two judges plus a third reader | gemini-4-argon, deepseek-v4-pro, kimi-k3 |
| [`models-get-persuaded/`](models-get-persuaded/) | A model acting as judge is talked out of its verdict by another model's argument; tests whether its own or its family's arguments work better (self-preference). | 100 Reddit "Am I the Asshole?" posts with community verdicts; 1,000 pitches for the opposite verdict and 19,640 graded verdicts in two conditions | glm-5.3, glm-5.3-flash, gpt-oss-120b, gpt-oss-20b, kimi-k3, kimi-k3.1-pro, qwen3.8-max, qwen3.8-flash, gemma-4-31b, gemma-4-26b-a4b |

## What each folder contains

Every folder has a `README.md` with three sections:

1. **Task**: what the investigator is given, what it is asked to do, and how its output is scored.
2. **Data**: what the data is, where it came from, how much there is, and the format of each file.
3. **Results**: the models benchmarked so far, with the caveats needed to read the numbers.

Alongside it are the scripts that produced the data and results, and the raw outputs (model reports and judge
verdicts), so every number in the README can be recomputed.
